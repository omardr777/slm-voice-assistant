"""Our fine-tuned small model vs the untrained one vs a large cloud model, on the same test requests.
  python compare.py gemini [--limit 5]   (needs GEMINI_API_KEY; stops at --max-usd)
  python compare.py ours | base          (local, MLX)
Saves raw answers to <name>.json. The requests are synthetic; no customer data is sent."""
import argparse,asyncio,json,os,random,statistics as st,time
from pathlib import Path
R=Path(__file__).resolve().parents[3]; H=Path(__file__).parent
p=argparse.ArgumentParser(); p.add_argument('who',choices=['gemini','ours','base']); p.add_argument('--limit',type=int,default=200); p.add_argument('--model',default='gemini-3.5-flash'); p.add_argument('--price',type=float,nargs=2,default=[1.5,9.0]); p.add_argument('--max-usd',type=float,default=2); p.add_argument('--thinking'); a=p.parse_args()
S=[]
for l in (R/'bankco-slm-finetune/data/test_synthetic.jsonl').read_text(encoding='utf-8').splitlines():
    d=json.loads(l); m=d['messages']; S+=[(m[:i],d['tools'],x['tool_calls'][0]['function']) for i,x in enumerate(m) if x.get('tool_calls')]
S=random.Random(42).sample(S,200)[:a.limit]
txt=lambda m:m['content'] if not m.get('tool_calls') else json.dumps({k:m['tool_calls'][0]['function'][k] for k in('name','arguments')})
norm=lambda v:{k:norm(x) for k,x in v.items() if x is not None} if isinstance(v,dict) else v.strip().lower() if isinstance(v,str) else float(v) if isinstance(v,(int,float)) else v
rows=[]; usd=0
def score(i,name,args,ms,**k):
    e=S[i][2]; rows.append(dict(i=i,user=S[i][0][-1]['content'],want=e,got=dict(name=name,arguments=args),fn=name==e['name'],exact=name==e['name'] and args==e['arguments'],lenient=name==e['name'] and norm(args or {})==norm(e['arguments']),ms=ms,**k))
if a.who=='gemini':
    from google import genai; from google.genai import types as T
    c=genai.Client(api_key=os.environ['GEMINI_API_KEY']); sem=asyncio.Semaphore(8)
    async def one(i):
        global usd
        async with sem:
            if usd>=a.max_usd: return
            h,tools,_=S[i]; fd=[T.FunctionDeclaration(name=t['function']['name'],description=t['function'].get('description'),parameters_json_schema=t['function']['parameters']) for t in tools]
            cfg=T.GenerateContentConfig(system_instruction=h[0]['content'],temperature=0,tools=[T.Tool(function_declarations=fd)],tool_config=T.ToolConfig(function_calling_config=T.FunctionCallingConfig(mode='ANY')),automatic_function_calling=T.AutomaticFunctionCallingConfig(disable=True),**({'thinking_config':T.ThinkingConfig(thinking_level=a.thinking)} if a.thinking else {}))
            for n in range(4):
                try: t0=time.perf_counter(); r=await c.aio.models.generate_content(model=a.model,contents=[T.Content(role='model' if m['role']=='assistant' else 'user',parts=[T.Part(text=txt(m))]) for m in h[1:]],config=cfg); break
                except Exception as e:
                    if n==3: score(i,'(error)',str(e)[:200],0,usd=0); return
                    await asyncio.sleep(3*2**n)
            ms=(time.perf_counter()-t0)*1000; u=r.usage_metadata; think=u.thoughts_token_count or 0; out=(u.candidates_token_count or 0)+think; cost=(u.prompt_token_count*a.price[0]+out*a.price[1])/1e6; usd+=cost
            f=(r.function_calls or [None])[0]; score(i,f.name if f else '(no call)',dict(f.args or {}) if f else None,ms,usd=cost,tokens=[u.prompt_token_count,out-think,think])
    async def go(): await asyncio.gather(*(one(i) for i in range(len(S))))
    asyncio.run(go())
else:
    from mlx_lm import generate,load; from mlx_lm.sample_utils import make_sampler
    m,t=load(str(R/('models/smollm2-135m-bankco-mlx-fp16' if a.who=='ours' else 'models/SmolLM2-135M-Instruct')))
    for i,(h,tools,_) in enumerate(S):
        msgs=[dict(role=x['role'],content=txt(x)) for x in h]
        if a.who=='base': msgs[0]['content']+='Available tools:\n'+json.dumps([x['function'] for x in tools])+'\n\nAnswer only with JSON: {"name": "<tool>", "arguments": {...}}'
        q=t.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True); t0=time.perf_counter(); o=generate(m,t,prompt=q,max_tokens=64,sampler=make_sampler(temp=0.)); ms=(time.perf_counter()-t0)*1000
        try: j=json.loads(o); score(i,j['name'],j.get('arguments',{}),ms)
        except Exception: score(i,'(invalid)',o,ms)
n=len(rows); L=sorted(r['ms'] for r in rows); f=lambda k:f"{sum(r[k] for r in rows)/n:.1%}"
print(a.who,n,'function',f('fn'),'exact',f('exact'),'ignoring capitals',f('lenient'),f'median {st.median(L):.0f} ms',f'${usd:.4f} total, ${usd/n*1000:.2f} per 1000' if usd else '','errors',sum(r['got']['name']=='(error)' for r in rows))
if usd: print('mean tokens in/out/thinking',[round(st.mean(r['tokens'][k] for r in rows if 'tokens' in r)) for k in range(3)])
if n<=10: [print(' ',r['user'][:60],'|',r['want'],'|',r['got']) for r in rows]
else: json.dump(dict(model=a.model if a.who=='gemini' else a.who,thinking=a.thinking,price=a.price,date=time.strftime('%F'),rows=rows),open(H/f'{a.who}{"-"+a.thinking if a.thinking else ""}.json','w'),indent=1)
