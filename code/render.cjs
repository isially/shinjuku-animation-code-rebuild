// One-command Windows entry point for the code-generated reconstruction.
const {spawnSync}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const here=__dirname;
const py=process.env.CODEX_PYTHON||process.env.PYTHON||'python';
const out=path.resolve(here,'../output/新宿决战_矢量逐帧代码重绘.mp4');
const score=path.resolve(here,'../output/original_score.wav');
function run(script,args=[]){const p=spawnSync(py,[path.join(here,script),...args],{stdio:'inherit'});if(p.error)throw p.error;if(p.status!==0)process.exit(p.status||1)}
if(!fs.existsSync(score))run('make_audio.py');
run('rebuild_from_reference.py',['--clusters','40','--out',out,...process.argv.slice(2)]);
