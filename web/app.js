(()=>{
const el=id=>document.getElementById(id),v=id=>el(id).value,html=(id,s)=>el(id).innerHTML=s,esc=x=>String(x).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const buttons=['分子输入','靶点预测','疾病线索','分子对接','构象验证','文献检索']
let files={},rank=null,target='',job=null,result=null,busy=false,tab=0,viewer=null,display=null,choice='',details=null
const opts=a=>a.map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join('')
const sel=(id,name,a)=>`<label>${name}<select id="${id}">${opts(a)}</select></label>`
const field=(id,name,x='',type='text')=>`<label>${name}<input type="${type}" id="${id}" value="${esc(x)}"></label>`
const btn=(id,x)=>`<button id="${id}">${x}</button>`
const set=(s,bad=false)=>{el('status').className=bad?'bad':'';el('status').textContent=s}
const run=async fn=>{if(busy)return;busy=true;document.querySelector('main').inert=true;set('正在本机处理，请稍候…')
try{await fn()}catch(e){set(e.message,true)}finally{busy=false;document.querySelector('main').inert=false}}
const click=(id,fn)=>el(id).onclick=()=>run(fn)
async function ask(task,d={}){
 const r=await fetch('/run',{method:'POST',headers:{'Content-Type':'application/json','X-Lab-Session':window.LOCAL_SECRET},body:JSON.stringify({task,drug:v('drug'),...d})})
 if(!r.ok)throw Error('请求失败，请从启动计算版.cmd 打开页面')
 const stream=r.body.getReader(),decoder=new TextDecoder();let s=''
 while(true){const {value,done}=await stream.read();if(done)break;s+=decoder.decode(value,{stream:true});let rows=s.split('\n');s=rows.pop()
 for(const row of rows){let a=JSON.parse(row);if(a.error)throw Error(a.error);if(a.result)return a.result;if('progress'in a)set('AutoDock Vina 对接进度　'+a.progress+'%')}}
 throw Error('本地连接已关闭')
}
function table(id,a,cb){
 html(id,'<div class=scroll><table><thead><tr>'+a[0].map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+a.slice(1).map(x=>'<tr>'+x.map(t=>'<td>'+esc(t)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>')
 if(cb)el(id).querySelectorAll('tbody tr').forEach((e,i)=>e.onclick=()=>{el(id).querySelectorAll('tr').forEach(t=>t.classList.remove('active'));e.classList.add('active');cb(a[i+1],i)})
}
function page(i){
 tab=i;el('view').hidden=true;if(viewer)viewer.clear()
 html('below','');html('controls','');html('output','');html('page',buttons[i])
 el('tabs').querySelectorAll('button').forEach((e,k)=>e.classList.toggle('active',i===k))
 set('当前分子　'+(v('drug')||'尚未选择')+'　·　文件来自 raw 目录')
 if(i===0){
 html('controls',btn('read','读取分子')+'<p>把药物 SDF 和受体 PDB 放入 raw 文件夹，再点刷新。文件名可自定，默认优先 drug.sdf。</p>')
 html('output','<h3>从药物结构出发，寻找候选靶点</h3><p>每份 SDF 读取第一个分子。开始前请核对分子身份、立体化学和电荷。不同药物可分别保存为不同文件。</p>')
 click('read',inspect)
 }else if(i===1){
 html('controls',sel('fp','指纹',['Morgan','路径指纹'])+field('radius','Morgan 半径',2,'number')+sel('bits','长度（位）',[2048,1024,4096,512])+btn('predict','运行靶点预测'))
 if(rank){el('fp').selectedIndex=rank.fp=='path'?1:0;el('radius').value=rank.radius;el('bits').value=rank.bits;ranking()}
 else html('output','<h3>以参考配体的最高 Tanimoto 相似度排序</h3><p>按 InChIKey 的连接信息去重并排除查询分子。得分表示结构相似度，不是结合概率。</p>')
 el('fp').onchange=()=>el('radius').disabled=!!el('fp').selectedIndex;el('fp').onchange()
 click('predict',async()=>{let d={fp:el('fp').selectedIndex?'path':'morgan',radius:Number(v('radius')),bits:Number(v('bits'))};rank={...await ask('rank',d),...d};target='';ranking();set('筛选完成。完整排名已保存到 results/'+rank.id+'/targets.csv')})
 }else if(i===2){
 html('controls',field('targets','靶点标签，多个用英文逗号分隔',target)+field('term','适应证英文关键词，可留空')+btn('search','查询上市药物'))
 html('output','<p>输入靶点，或点击排名中的某一行带入靶点。匹配任一所选标签，按药名去重。</p>')
 click('search',async()=>{target=v('targets');const z=await ask('disease',{targets:target,term:v('term')});html('output','<h3>适应证分布</h3><div id=stats></div><p>点击适应证可带入筛选框，再次查询即可筛选药物。关联不代表因果。</p><div id=hits></div>');table('stats',z.terms,row=>el('term').value=row[0]);table('hits',z.table);set('匹配 '+(z.table.length-1)+' 种已上市药物')})
 }else if(i===3)docking()
 else if(i===4)show()
 else{
 html('controls',field('query','药物名、靶点与疾病关键词',[details?.name||v('drug').replace(/\.sdf$/i,''),target].join(' '))+btn('pub','生成检索链接'))
 html('output','<p>建议使用英文通用药名与靶点名称，分别查找结合实验、动物研究与人体证据。点击链接才会联网。</p>')
 el('pub').onclick=()=>{const q=encodeURIComponent(v('query').trim());html('below',`<a href="https://pubmed.ncbi.nlm.nih.gov/?term=${q}" target="_blank" rel="noreferrer">在 PubMed 检索 ↗</a>　<a href="https://europepmc.org/search?query=${q}" target="_blank" rel="noreferrer">在 Europe PMC 检索 ↗</a>`)}
 }
}
async function inspect(){
 details=await ask('drug');const d=details
 html('output',`<h3>${esc(d.name)}</h3><img src="data:image/png;base64,${d.image}"><pre>分子式　${esc(d.formula)}　　 重原子　${d.heavy}　　 形式电荷　${d.charge}\nInChIKey　${esc(d.key)}\nSMILES　${esc(d.smiles)}</pre>${btn('go','设置靶点预测 →')}`)
 el('go').onclick=()=>page(1);set('已读取 raw/'+v('drug'))
}
function ranking(){
 html('output',`<h3>${rank.fp}　·　${rank.bits} 位　·　${rank.count} 个参考结构　·　${rank.table.length-1} 个靶点标签</h3>点击一行查看该靶点的疾病线索。${field('filter','搜索靶点或参考分子')}<div id=hits></div>`)
 el('filter').oninput=()=>table('hits',rank.table.filter((r,i)=>!i||r.join(' ').toLowerCase().includes(v('filter').toLowerCase())),row=>{target=row[1];page(2)})
 el('filter').oninput()
}
function docking(){
 html('controls',sel('pdb','晶体结构 · PDB',files.pdb)+btn('scan','读取链与共晶配体')+sel('qt','或使用已制备的刚性 PDBQT',['',...files.pdbqt])+btn('manual','使用 PDBQT 并手动定位')+'<p>受体必须与研究靶点对应。蛋白结构可从 <a href="https://www.rcsb.org/" target="_blank" rel="noreferrer">RCSB PDB</a> 获取。</p>')
 html('output','<h3>选择一份受体</h3><p>普通蛋白质可使用 PDB 第一模型。含金属、辅因子或特殊残基时，请仔细检查制备结果，必要时使用预先处理的受体 PDBQT。</p>')
 click('scan',async()=>{let p=v('pdb');const a=await ask('pdb',{pdb:p});configure({pdb:p},a)})
 el('manual').onclick=()=>{if(!v('qt'))return set('请先选择 raw 下的 PDBQT 文件',true);configure({qt:v('qt')})}
 el('qt').onchange=el('pdb').onchange=()=>{html('output','请按左侧按钮确认新受体。');html('below','')}
}
function configure(src,a){
 let xyz=(id,n)=>'<div class=row>'+['X','Y','Z'].map(x=>field(id+x,x,n,'number')).join('')+'</div>'
 html('output','<h3>'+esc(src.pdb||src.qt)+'</h3>'+(a?`<label>蛋白链（默认全部，按 Ctrl 多选；_ 表示空链名）<select multiple id=chains>${opts(a.chains)}</select></label>${sel('site','定位配体 · 选择后自动计算重原子几何中心，留空则手填',['',...Object.keys(a.sites)])}<label>需要保留的金属或辅因子（默认移除水及所有非蛋白组分）<select multiple id=keep>${opts(Object.keys(a.sites))}</select></label><label><input type=checkbox id=omit> 允许 Meeko 略去无法制备的残基，需核对 prep.log</label>`:'')+
 '<b>搜索盒中心（Å）</b>'+xyz('c','')+'<b>搜索盒边长（Å）</b>'+xyz('s',24)+'<div class=row>'+field('ex','搜索强度',16,'number')+field('modes','最多构象',9,'number')+field('seed','随机种子',2026,'number')+field('cpu','CPU 线程',4,'number')+'</div>'+
 '<label><input type=checkbox id=deprot> 单个一级磺酰胺去质子化（默认保留 SDF 电荷，不自动预测 pH）</label>'+sel('ref','可选实验参照 · 同一坐标系下相同配体的三维 SDF。无参照请留空',['',...files.sdf])+
 btn('prepare','制备对接文件')+'<div id=plan></div>')
 html('below','');set('请核对受体、保留组分与配体电荷。制备完成后可运行 Vina。')
 if(a){
  for(const x of el('chains').options)x.selected=true
  el('site').onchange=()=>['X','Y','Z'].forEach((x,j)=>{let c=a.sites[v('site')];el('c'+x).value=c?c[j]:'';el('c'+x).readOnly=!!c})
 }
 const multi=id=>Array.from(el(id).selectedOptions,x=>x.value)
 const vector=id=>['X','Y','Z'].map(x=>{if(!v(id+x))throw Error('请填写完整的盒中心和边长');return Number(v(id+x))})
 el('output').oninput=()=>{if(el('plan'))html('plan','')}
 click('prepare',async()=>{
  if(a&&!multi('chains').length)throw Error('至少选一条蛋白链')
  const d={...src,center:vector('c'),size:vector('s'),ref:v('ref'),deprot:el('deprot').checked,seed:v('seed'),num_modes:v('modes'),cpu:v('cpu'),exhaustiveness:v('ex')}
  if(a)Object.assign(d,{chains:multi('chains'),site:v('site'),keep:multi('keep'),omit:el('omit').checked})
  job=await ask('prep',d);result=null
  html('plan',`<pre>${job.ff}　配体净电荷 ${job.charge}\n${esc(job.config)}</pre>${btn('vina','开始 Vina 对接')}`)
  set('制备完成　results/'+job.id);el('plan').scrollIntoView()
  click('vina',async()=>{result=await ask('vina',{id:job.id});page(4)})
 })
}
function show(){
 if(!result){html('output','<p>请先在「分子对接」中制备并运行当前药物。选择不同的蛋白或配体可重复实验。每次结果均保存在独立的 results 子目录。</p>'+btn('again','选择受体'));el('again').onclick=()=>page(3);return}
 set('本次结果　results/'+result.id+'/scores.csv')
 html('controls','<p>拖动旋转，滚轮缩放。青色为预测构象，金色为可选的实验参照。</p>'+btn('reset','聚焦配体')+btn('whole','显示受体全貌'))
 html('output','<p>点击下方任一行切换构象。实验 RMSD 仅在提供同坐标系参照时计算，不对配体再次拟合。最近距离为重原子间距离，不能单独确认氢键。</p>')
 html('below','<div id=poses></div>')
 el('view').hidden=false
 function draw(i){
  try{
   if(!viewer)viewer=$3Dmol.createViewer(el('view'),{backgroundColor:'#102e44'})
   viewer.clear();viewer.resize()
   const r=viewer.addModel(result.receptor,'pdbqt')
   r.setStyle({},{cartoon:{color:'#6797ac',opacity:.72}})
   const lig=viewer.addModel(result.poses[i],'sdf')
   lig.setStyle({},{stick:{colorscheme:'cyanCarbon',radius:.2}})
   if(result.ref)viewer.addModel(result.ref,'sdf').setStyle({},{stick:{color:'#ffc44d',radius:.12}})
   r.setStyle({within:{distance:4.5,sel:{model:lig}}},{stick:{radius:.1,colorscheme:'grayCarbon'}})
   el('reset').onclick=()=>{viewer.zoomTo({model:lig});viewer.render()}
   el('whole').onclick=()=>{viewer.zoomTo();viewer.render()}
   el('reset').click()
  }catch(e){set('三维显示不可用，请使用支持 WebGL 的浏览器。结果已保存在 results/'+result.id,true)}
 }
 table('poses',result.table,(_,i)=>draw(i));el('poses').querySelector('tbody tr').click()
}
function reset(){details=rank=job=result=null;target='';page(0)}
async function refresh(){
 const old=v('drug');files=await ask('files');html('drug',opts(files.sdf))
 if(files.sdf.includes(old))el('drug').value=old;else if(files.sdf.includes('drug.sdf'))el('drug').value='drug.sdf'
 reset()
}
html('tabs',buttons.map((s,i)=>btn('t'+i,s)).join(''))
buttons.forEach((_,i)=>el('t'+i).onclick=()=>{if(!busy&&files.sdf)page(i)})
el('drug').onchange=reset;click('refresh',refresh);run(refresh)
})()

