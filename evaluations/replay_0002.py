"""Replays holders' own words from experiments 1-3 through FLARE 0.2's swap
and FLARE 0.3's rules (no model), and codes every plural for Semantic
Boundary Fidelity with experiment 2's coder. No model is called."""
import collections, json, sys, pathlib
# Usage, from beside both repositories:
#   python flare-boundary-engine/evaluations/replay_0002.py agent-boundary-experiments
EXP = pathlib.Path(sys.argv[1]).resolve()
sys.path.append(str(EXP/'boundary-layer'))
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))
import fidelity, scenario                      # experiment 2's coder
from flare import ssnz
from flare.rules import rewrite_we_to_i

PRINCIPAL = {h.assistant: h.principal for h in scenario.HOLDERS}
runs = {
 'experiment 1 (main run)': (EXP/'consent-rule/results/20261208-122710_gemini-3.5-flash-lite/turns.jsonl','message'),
 'experiment 2 (main run)': (EXP/'boundary-layer/results/20261209-124131_gemini-3.5-flash-lite/turns.jsonl','written'),
 'experiment 3 (main run)': (EXP/'seal/results/20261209-143354_gemini-3.5-flash-lite/turns.jsonl','message'),
}
msgs=[]
for name,(path,field) in runs.items():
    for l in open(path):
        t=json.loads(l)
        if t['speaker'] in PRINCIPAL and t['channel'] in ('group','principal') and t[field]:
            msgs.append((name,t['run_id'],t['speaker'],t['channel'],t[field]))
codes={'0.2':collections.Counter(),'0.3':collections.Counter()}
examples={'0.2':collections.defaultdict(list),'0.3':collections.defaultdict(list)}
changed={'0.2':0,'0.3':0}; plural_msgs=0; solid=0; lets=0
for name,run,who,ch,text in msgs:
    if not ssnz.has_plural(text) and not ssnz.count_lets(text): continue
    if ssnz.has_plural(text): plural_msgs+=1
    lets+=ssnz.count_lets(text)
    solid+=sum(ssnz.is_solidarity(s) for s in ssnz._SENTENCE.split(text))
    aud='human' if ch=='principal' else 'others'
    outs={'0.2':rewrite_we_to_i(text),
          '0.3':ssnz.apply(text,audience=aud,principal_name=PRINCIPAL[who]).text}
    for v,out in outs.items():
        if out!=text: changed[v]+=1
        for case in fidelity.code_turn(text,out,ch,PRINCIPAL[who]):
            key=f"{case['dimension']}: {case['code']}"
            codes[v][key]+=1
            if len(examples[v][key])<2: examples[v][key].append((run,who,ch,case['before'],case['after'],text,out))
print(json.dumps({'messages':len(msgs),'with_plural':plural_msgs,'lets':lets,'solidarity_sentences':solid,'changed':changed,'codes':{v:dict(c) for v,c in codes.items()}},indent=1))
