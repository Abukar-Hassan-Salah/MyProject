'use strict';
const toggle=document.querySelector('[data-toggle-menu]');
if(toggle){toggle.addEventListener('click',()=>{const sidebar=document.querySelector('#sidebar');const open=sidebar.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open));});}
const sandbox=document.getElementById('sandbox-form');
if(sandbox){
 sandbox.addEventListener('submit',async event=>{
   event.preventDefault();
   const output=document.getElementById('sandbox-output');
   output.textContent='Calculating illustrative response…';
   const fields=['attendance_pct','assessment_avg','missing_assignments','lms_active_days_14','course_progress_pct'];
   const data=Object.fromEntries(fields.map(field=>{const el=document.getElementById(field);return[field,el.value.trim()===''?null:Number(el.value)];}));
   try {
     const response=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':document.querySelector('meta[name="csrf-token"]').content},body:JSON.stringify(data)});
     const result=await response.json();
     if(!response.ok)throw Error(typeof result.detail==='string'?result.detail:'Please check input ranges.');
     output.replaceChildren();
     const header=document.createElement('div');header.className='simulation-output-header';
     const score=document.createElement('div');score.className='simulation-score';score.textContent=result.probability===null?'—':Math.round(result.probability*100)+'%';
     const band=document.createElement('span');band.className='risk-pill '+result.band.toLowerCase().replaceAll(' ','-');band.textContent=result.band;
     header.append(score,band);output.append(header);
     const notice=document.createElement('p');notice.className='simulation-note';notice.textContent=result.notice;output.append(notice);
     const heading=document.createElement('h3');heading.textContent='Most influential model signals';output.append(heading);
     const factorList=document.createElement('ul');factorList.className='simulation-list';
     (result.factors||[]).forEach(f=>{const li=document.createElement('li');li.textContent=f.label+' — '+f.detail;factorList.append(li);});
     if(!result.factors.length){const li=document.createElement('li');li.textContent='Not enough complete inputs for an estimate.';factorList.append(li);}
     output.append(factorList);
     const heading2=document.createElement('h3');heading2.textContent='Supportive options to review';output.append(heading2);
     const suggestions=document.createElement('ul');suggestions.className='simulation-list';
     (result.recommendations||[]).forEach(item=>{const li=document.createElement('li');li.textContent=item;suggestions.append(li);});output.append(suggestions);
   } catch(err){output.textContent='Unable to complete analysis: '+err.message;}
 });
}
