# ruff: noqa: E501
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from typing import Any

import pytest

from task_offloading.semantic.adjudication_form import render_pilot_adjudication_form
from task_offloading.semantic.benchmark import ANNOTATION_FIELDS


def _form(session: str = "pilot") -> str:
    annotation = {
        field: {"status": "not_stated", "evidence": []} for field in ANNOTATION_FIELDS
    }
    left = copy.deepcopy(annotation)
    for field, value in (
        ("domain", {"value": "consumer"}),
        ("privacy", {"data_class": "sensitive"}),
        ("reliability", {"tier": "standard", "min_success_probability": 0.95}),
        ("accuracy", {"tier": "high", "min_score": 0.97, "metric": "F1"}),
    ):
        left[field] = {"status": "explicit", "evidence": ["örnek"], **value}
    corpus = [
        {
            "task_id": "v2p_0001",
            "task_text": "Örnek </script><img src=x> görev.",
            "user_policy_text": None,
            "task_content_sha256": "c" * 64,
        }
    ]
    a = [{"task_id": "v2p_0001", "annotation": left}]
    b = [{"task_id": "v2p_0001", "annotation": annotation}]
    original = copy.deepcopy((corpus, a, b))
    rendered = render_pilot_adjudication_form(
        corpus,
        a,
        b,
        source_sha256={"annotator_a": "a" * 64, "annotator_b": "b" * 64},
        session=session,
    )
    assert (corpus, a, b) == original
    return rendered


def _extract(form: str) -> tuple[dict[str, Any], str]:
    payload = re.search(
        r'<script type="application/json" id="adjudication-payload">(.*?)</script>',
        form,
        re.S,
    )
    logic = re.search(r'<script id="adjudication-logic">(.*?)</script>', form, re.S)
    assert payload and logic
    return json.loads(payload[1]), logic[1]


def test_review_is_unselected_escaped_and_bound_to_original_answers() -> None:
    form = _form()
    payload, _ = _extract(form)
    assert len(payload["items"]) == 4
    assert form.count('<option value="">Karar seçin</option>') == 4
    assert "<img src=x>" not in form
    assert "Örnek &lt;/script&gt;&lt;img src=x&gt; görev." in form
    assert payload["items"][0]["task_text"] == "Örnek </script><img src=x> görev."
    assert "construction_labels" not in form
    assert "__ADJUDICATION_" not in form


def test_submission_hashes_are_required() -> None:
    with pytest.raises(ValueError, match="SHA-256"):
        render_pilot_adjudication_form([], [], [], source_sha256={})


def test_preflight_and_pilot_have_separate_source_fingerprints() -> None:
    pilot, _ = _extract(_form())
    preflight, _ = _extract(_form("preflight"))
    assert preflight["session"] == "preflight"
    assert pilot["form_sha256"] != preflight["form_sha256"]
    assert "Küçük deneme hakem karar formu" in _form("preflight")


@pytest.mark.parametrize("session", ["pilot", "preflight"])
def test_browser_logic_saves_restores_and_exports_only_human_choices(
    session: str,
) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is needed to execute offline form JavaScript")
    payload, script = _extract(_form(session))
    harness = r"""
const assert = require('assert');
const vm = require('vm');
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const storage = new Map();
let downloaded = null;
function browser() {
  const nodes = {};
  function element() {
    return {value:'',textContent:'',disabled:false,listeners:{},
      classList:{toggle:function(){}},
      addEventListener:function(event, callback){this.listeners[event]=callback;}};
  }
  nodes['adjudication-payload'] = element();
  nodes['adjudication-payload'].textContent = JSON.stringify(input.payload);
  ['progress','download','save-status','error'].forEach(function(id){nodes[id]=element();});
  input.payload.items.forEach(function(item){
    ['decision-','note-','answer-a-','answer-b-'].forEach(function(prefix){nodes[prefix+item.index]=element();});
  });
  const context = vm.createContext({
    document:{getElementById:function(id){return nodes[id];},
      body:{appendChild:function(){}},
      createElement:function(){return {click:function(){downloaded=this.download;},remove:function(){}};}},
    localStorage:{getItem:function(k){return storage.get(k)||null;},setItem:function(k,v){storage.set(k,v);}},
    Blob:function(parts){this.parts=parts;},
    URL:{createObjectURL:function(){return 'blob:test';},revokeObjectURL:function(){}},
    setTimeout:function(callback){callback();}
  });
  vm.runInContext(input.script, context);
  return {nodes:nodes, context:context};
}
let page = browser();
assert.strictEqual(page.nodes.download.disabled, true);
assert.throws(function(){vm.runInContext('buildSubmission()',page.context);},/Her alan/);
const choices = ['annotator_a','annotator_b','neither','unresolved'];
input.payload.items.forEach(function(item,index){
  page.nodes['decision-'+item.index].value=choices[index];
  page.nodes['note-'+item.index].value='İnsan gerekçesi '+index;
  page.nodes['decision-'+item.index].listeners.change();
});
assert.strictEqual(page.nodes.download.disabled, false);
page = browser();
assert.strictEqual(page.nodes.download.disabled, false);
const result = JSON.parse(JSON.stringify(vm.runInContext('buildSubmission()',page.context)));
assert.strictEqual(result.length,4);
result.forEach(function(row,index){
  assert.strictEqual(row.decision,choices[index]);
  assert.strictEqual(row.rationale,'İnsan gerekçesi '+index);
  assert.deepStrictEqual(row.source_sha256,input.payload.source_sha256);
  assert.strictEqual(row.label_status,'human_adjudication_decisions_pending_validation');
  assert.strictEqual(row.session,input.payload.session);
  assert.strictEqual(row.record_type,input.payload.session+'_adjudication_decision');
  const expected=index===0?input.payload.items[index].left:index===1?input.payload.items[index].right:null;
  assert.deepStrictEqual(row.selected_annotation,expected);
});
page.nodes.download.listeners.click();
assert.strictEqual(downloaded,'adjudicator_1.expanded_v2.'+input.payload.session+'.jsonl');
console.log('draft restore, A/B mapping, unresolved decisions, download: OK');
"""
    completed = subprocess.run(
        [node, "-e", harness],
        input=json.dumps({"payload": payload, "script": script}, ensure_ascii=True),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
