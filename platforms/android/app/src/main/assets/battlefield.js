
'use strict'
const by=id=>document.getElementById(id), all=s=>Array.from(document.querySelectorAll(s))
const paths={
 down:'M5 9l7 7 7-7', pin:'M19 10c0 5-7 12-7 12S5 15 5 10a7 7 0 1 1 14 0ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 doc:'M6 2h8l5 5v15H5V2zM14 2v6h5M9 12h6M9 16h6',
 target:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M12 1v5m0 12v5M1 12h5m12 0h5M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
 import:'M4 15v5h16v-5M12 3v12m-5-5 5 5 5-5',export:'M4 15v5h16v-5M12 15V3m-5 5 5-5 5 5',
 expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6', undo:'M9 4 3 10l6 6M3 10h10q8 0 8 9',redo:'M15 4l6 6-6 6m6-6H11q-8 0-8 9',
 erase:'m3 14 11-11 7 7-11 11H8l-5-5zM9 8l7 7M8 21h14'
}
const icon=n=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[n]+'"/></svg>'
all('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)))
all('i[data-icon]').forEach(el=>el.replaceWith(el.firstElementChild))
all('.owner').forEach(el=>el.insertAdjacentHTML('beforeend','<i class="bolt"></i>'.repeat(4)))

function hexLabel(key){
    const [row,col]=key.split('-');
    return String.fromCharCode(64+Number(col))+row;
}
const art=name=>'map-art/'+name+'.svg';
for(const side of ['red','blue'])by(side).src=art(side+'-objective');
for(const id of ['choose','import','export','edit','save','cancel','delete','mission','load']){
    const action=({mission:'choose',load:'import'})[id]||id;
    by(id).onclick=()=>{location.href='hangar:'+action;};
}

let mapData,editingMap=false,selected,expanded=false,messageTimer;
function expandMap(value){
    expanded=value;
    by('console').classList.toggle('expanded',value);
    by('focusKey').querySelector('span').textContent=value?'Restore Map':'Expand Map';
}
by('focusKey').onclick=()=>expandMap(!expanded);

function notify(text){
    clearTimeout(messageTimer);
    by('message').textContent=text;
    by('message').hidden=false;
    messageTimer=setTimeout(()=>by('message').hidden=true,3000);
}

function loadMap(text,edit) {
    const data=JSON.parse(text);
    if(!edit || data.scenario?.id!==mapData?.scenario?.id)selected=null;
    mapData=data;
    editingMap=edit;
    expandMap(false);
    by('console').hidden=!data.scenario;
    by('empty').hidden=!!data.scenario;
    by('empty').querySelector('p').textContent=data.message||'';
    if(data.scenario)showBattlefield(data);
}
function boardDraft() {return mapData?.scenario || null;}

function showBattlefield(data) {
    const board=by('board');
    const {scenario,special,tokens,stars,columns}=data;
    const cells=()=>Object.entries(scenario.cells);
    let colors=data.colors,filter=null,erasing=false;
    let brush={layer:'terrain',value:'height1'},stroke=null,last=null,pointer=null;
    const past=[],future=[],pads=[],targets=[];
    board.replaceChildren();
    const add=(parent,tag,text,style)=>{
        const el=document.createElement(tag);
        if(style)el.className=style;
        el.textContent=text;
        parent.append(el);
        return el;
    };
    function symbol(parent,name){
        const img=add(parent,'img','','symbol');
        img.src=art(name);img.alt='';
    }

    by('console').classList.toggle('editing',editingMap);
    for(const id of ['brief','locator','focusKey','edit','export'])by(id).hidden=editingMap;
    for(const id of ['missionForm','cancel','save','eraser','undo','redo'])by(id).hidden=!editingMap;
    by('delete').hidden=!editingMap||!data.revision;
    by('rulebox').hidden=true;
    by('missionName').textContent=scenario.name||'New Scenario';
    by('place').textContent=scenario.location;
    by('left').querySelector('h2').textContent=editingMap?'Mission Editor':'Mission Briefing';
    by('left').scrollTop=by('bank').scrollTop=0;
    for(const [label,field] of data.fields){
        const input=by(field+'Field');
        input.value=scenario[field];
        input.oninput=()=>{scenario[field]=input.value;};
    }
    for(const name of ['overview','objectives']){
        by(name).onclick=()=>{
            by('text').textContent=scenario[name];
            by('text').scrollTop=0;
            for(const id of ['overview','objectives'])by(id).setAttribute('aria-pressed',id===name);
            showRule(null);
        };
    }
    by('overview').click();
    for(let i=0;i<2;i++)by('player'+(i+1)).textContent='P'+(i+1)+' · '+data.players[i];

    const locator=by('locator');
    locator.replaceChildren();
    if(data.objectives.length)add(locator,'div','Objective locator','strap');
    for(const [number,key,points] of data.objectives){
        const btn=add(locator,'button','','locate');
        const type=scenario.cells[key].token;
        symbol(btn,tokens[type][1]);
        add(btn,'span',(type==='objective'?'Objective ':'Special ')+number);
        add(btn,'span',hexLabel(key),'coord');
        if(points!=null){
            const value=add(btn,'span','','score');
            add(value,'strong',points);value.append('VP');
        }
        btn.onclick=()=>{filter=null;inspect(key);showRule(null);};
        targets.push({btn,key});
    }

    function showRule(value){
        const box=by('rulebox');
        by('locator').hidden=editingMap||!!value;
        box.hidden=!value;
        if(!value)return;
        box.replaceChildren();
        const caption=add(box,'h3',special[value][0]);
        const close=add(caption,'button','×','key');
        close.setAttribute('aria-label','Close terrain rules');
        close.onclick=()=>{filter=null;refreshKeys();showRule(null);};
        box.append(data.rules[value]);
        add(box,'div','Core Rules v1.2 · p. 39','small');
    }

    const markers=by('markerRows');
    let moving=null;
    const numbered=t=>t==='objective'||t==='special_objective';
    function editorTab(showMarkers){
        moving=null;
        by('markerPanel').hidden=!showMarkers;
        by('missionForm').hidden=showMarkers;
        by('markerTab').setAttribute('aria-pressed',showMarkers);
        by('missionTab').setAttribute('aria-pressed',!showMarkers);
        showRule(null);
        updateMarkers();
    }
    function updateMarkers(){
        const list=cells().filter(([,c])=>numbered(c.token)).sort(([,a],[,b])=>
            a.token===b.token?a.objective_number-b.objective_number:a.token==='objective'?-1:1);
        const scroll=markers.scrollTop;
        markers.replaceChildren();
        by('markerHelp').textContent=!list.length?
            'Place an Objective or Special Objective token on the map to edit it here.':
            moving?'Moving '+hexLabel(moving)+'. Tap an empty hex, or tap the marker again to cancel.':
            'Tap a marker, then an empty hex to move it. Use − and + to set VP. Tap − at 0 to clear.';
        for(const [key,c] of list){
            const row=add(markers,'div','','markerRow');
            const name=(c.token==='objective'?'Objective ':'Special ')+c.objective_number;
            const move=add(row,'button','','key');
            symbol(move,tokens[c.token][1]);
            add(move,'span',name+'\n'+hexLabel(key));
            move.setAttribute('aria-pressed',moving===key);
            move.setAttribute('aria-label','Move '+tokens[c.token][0]+' '+c.objective_number+' at '+hexLabel(key));
            move.onclick=()=>{
                if(pointer!==null)return;
                moving=moving===key?null:key;
                erasing=false;
                inspect(key);
                showRule(null);
                updateMarkers();
            };
            const minus=add(row,'button','−','key');
            minus.disabled=c.objective_vp==null;
            add(row,'span',(c.objective_vp??'—')+'\nVP','markerValue');
            const plus=add(row,'button','+','key');
            for(const [button,delta] of [[minus,-1],[plus,1]]){
                button.setAttribute('aria-label',(delta>0?'Increase ':'Decrease ')+name+' VP');
                button.onclick=()=>{
                    if(pointer!==null)return;
                    const before=JSON.stringify(scenario.cells);
                    moving=null;
                    const vp=(c.objective_vp??0)+delta;
                    if(vp<0)delete c.objective_vp;else c.objective_vp=vp;
                    remember(before);
                    inspect(key);
                    showRule(null);
                    updateMarkers();
                };
            }
        }
        markers.scrollTop=scroll;
    }
    function moveMarker(key){
        const source=moving;
        const origin=scenario.cells[source],target=scenario.cells[key];
        if(source!==key && target.token){
            by('markerHelp').textContent=hexLabel(key)+' is occupied. Choose an empty hex.';
            return;
        }
        moving=null;
        if(source!==key){
            const before=JSON.stringify(scenario.cells);
            for(const field of ['token','objective_number','objective_vp']){
                if(field in origin){target[field]=origin[field];delete origin[field];}
            }
            remember(before);
            paintCell(source);
            paintCell(key);
        }
        inspect(key);
        showRule(null);
        updateMarkers();
    }
    by('editorTabs').hidden=!editingMap;
    by('markerPanel').hidden=true;
    if(editingMap){
        by('markerTab').onclick=()=>editorTab(true);
        by('missionTab').onclick=()=>editorTab(false);
        editorTab(!!scenario.id);
    }

    const palette=by('palettes');
    palette.replaceChildren();
    for(const key of Object.keys(data.palettes))palette.add(new Option(key[0].toUpperCase()+key.slice(1),key));
    palette.value=scenario.palette;
    palette.onchange=()=>setPalette(palette.value);
    function legend(entries,layer){
        const group=by(layer);
        group.replaceChildren();
        for(const [value,entry] of Object.entries(entries)){
            const row=add(group,'button','','pad key');
            if(layer==='terrain'){
                add(row,'span','','hex');
                add(row,'span',entry);
            }else{
                symbol(row,entry[1]);add(row,'span',entry[0]);
            }
            const count=layer==='token'?add(row,'span','','count'):null;
            pads.push({row,layer,value,count});
            row.onclick=()=>{
                if(editingMap){
                    if(moving){moving=null;updateMarkers();}
                    brush={layer,value};erasing=false;
                    refreshKeys();
                }else{
                    const off=filter?.value===value;
                    const match=cells().find(([,c])=>c[layer]===value);
                    filter=off||!match?null:{layer,value};
                    if(filter)inspect(match[0]);else refreshKeys();
                    if(layer==='special_terrain')showRule(off?null:value);
                    else {
                        showRule(null);
                        if(!match)notify('No matching hexes on this map.');
                    }
                }
            };
        }
    }
    legend(data.terrain,'terrain');legend(special,'special_terrain');legend(tokens,'token');
    by('eraser').onclick=()=>{moving=null;erasing=!erasing;updateMarkers();refreshKeys();};
    function refreshKeys(){
        const active=moving?null:editingMap?brush:filter;
        const counts={};
        for(const [,c] of cells())if(c.token)counts[c.token]=(counts[c.token]||0)+1;
        for(const {row,value,count} of pads){
            row.setAttribute('aria-pressed',active?.value===value);
            if(count)count.textContent=String(counts[value]||0).padStart(2,'0');
        }
        for(const {btn,key} of targets)btn.setAttribute('aria-pressed',key===selected);
        by('toolsMode').textContent=moving?'Move':editingMap?(erasing?'Erase':'Brushes'):filter?'Highlight':'Map key';
        by('eraser').setAttribute('aria-pressed',erasing);
        if(!editingMap)for(const [key,groups] of pieces){
            const dim=!!filter&&scenario.cells[key][filter.layer]!==filter.value;
            for(const layer of [0,1,2,4])groups[layer].classList.toggle('dim',dim);
        }
    }
    const svg=(parent,tag,attrs)=>{
        const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
        for (const [attr,value] of Object.entries(attrs)) node.setAttribute(attr,value);
        parent.append(node); return node;
    };
    const step=Math.sqrt(3)*20;
    const width=40+(columns.length-1)*30,height=Math.max(...columns)*step;
    board.setAttribute('viewBox',[-35,-22,width+70,height+44].join(' '));
    board.setAttribute('aria-label',scenario.name+' · '+Object.keys(scenario.cells).length+' hexes');
    const layers=['ground','stars','decals','grid','tokens'].map(id=>svg(board,'g',{id}));
    const pieces=new Map();
    function image(parent,name,x,y,width,height) {
        return svg(parent,'image',{href:art(name),x:x-width/2,y:y-height/2,width,height});
    }
    function paintCell(key) {
        const cell=scenario.cells[key];
        let groups=pieces.get(key);
        if (!groups) {
            groups=layers.map(layer=>svg(layer,'g',{})); pieces.set(key,groups);
        } else for (const g of groups) g.replaceChildren();

        const [row,col] = key.split('-').map(Number);
        const x=20+30*(col-1), y=(row-.5+(col%2===0?.5:0))*step;
        const points = [[20,0],[10,step/2],[-10,step/2],[-20,0],[-10,-step/2],[10,-step/2]]
            .map(([dx,dy]) => [x+dx,y+dy].join(',')).join(' ');
        svg(groups[0],'polygon',{points,fill:colors[cell.terrain],'data-cell':key});
        if (palette.value==='space' && cell.terrain==='ground')
            for (const [dx,dy,r,fill] of stars[key] || [])
                svg(groups[1],'circle',{cx:x+20*dx,cy:y+20*dy,r:Math.max(.4,20*r),fill});
        if (cell.special_terrain)
            image(groups[2],special[cell.special_terrain][1],x,y,40,40).dataset.cell=key;
        svg(groups[3],'polygon',{points,fill:'none',stroke:'#030710','stroke-width':2,'stroke-linejoin':'round'});
        if (!cell.token) return;
        const marker=svg(groups[4],'g',{'data-cell':key});
        image(marker,tokens[cell.token][1],x,y,25,25);
        if (cell.objective_number != null) {
            svg(marker,'rect',{x:x+1,y:y-2,width:12,height:13,rx:2,fill:'#192022'});
            svg(marker,'text',{x:x+7,y:y+8,fill:'#ffb762','font-size':11,'font-family':'monospace','text-anchor':'middle'}).textContent=cell.objective_number;
        }
    }

    const scale=svg(board,'g',{id:'scale'});
    const ink='#99aaa6',accent='#ffb762';
    const tick=(x,y,x2,y2,color=ink)=>svg(scale,'line',{x1:x,y1:y,x2,y2,stroke:color,'stroke-width':.8});
    function mark(n,x,y){
        const txt=svg(scale,'text',{x,y:y+3.5,fill:ink,'text-anchor':'middle','font-size':11,'font-family':'monospace'});
        txt.textContent=typeof n==='number'?String(n).padStart(2,'0'):n;
        return txt;
    }
    const columnLabels=columns.map((_,i)=>{
        const x=20+i*30;
        tick(x,height+5,x,height+13);
        if(i<columns.length-1)for(let j=1;j<5;j++)tick(x+j*6,height+5,x+j*6,height+8);
        return mark(String.fromCharCode(65+i),x,-10);
    });
    const rowLabels=Array.from({length:Math.max(...columns)},(_,i)=>{
        const y=(i+.5)*step;
        for(const x of [-13,width+13])tick(x,y,x+(x<0?6:-6),y);
        return [mark(i+1,-23,y),mark(i+1,width+23,y)];
    });
    const outline=svg(board,'g',{id:'selection'});
    const ring=svg(outline,'polygon',{fill:'none',stroke:'#ffffe4','stroke-width':2.8,'stroke-linejoin':'round'});
    const pointerMark=svg(outline,'path',{fill:accent});

    function setPalette(name){
        colors=data.palettes[name];
        if(editingMap)scenario.palette=name;
        by('paletteName').textContent=palette.selectedOptions[0].textContent;
        const swatches=by('bank').querySelector('.swatches');
        swatches.replaceChildren();
        for(const {row,value,layer} of pads)if(layer==='terrain'){
            row.firstChild.style.setProperty('--fill',colors[value]);
            add(swatches,'i','').style.background=colors[value];
        }
        for(const [key] of cells())paintCell(key);
        inspect(selected);
    }
    function tileAt(x,y){
        const el=document.elementFromPoint(x,y);
        return el&&board.contains(el)?el.closest('[data-cell]')?.dataset.cell:null;
    }
    function inspect(key){
        selected=key;
        const c=scenario.cells[key];
        const [r,col]=key.split('-').map(Number);
        const y=(r-.5+(col%2===0?.5:0))*step;
        ring.setAttribute('points',pieces.get(key)[0].firstChild.getAttribute('points'));
        pointerMark.setAttribute('d','M-34 '+y+'v-5l7 5-7 5zM'+(width+34)+' '+y+'v-5l-7 5 7 5z');
        columnLabels.forEach((t,i)=>t.setAttribute('fill',i+1===col?accent:ink));
        rowLabels.forEach((pair,i)=>pair.forEach(t=>t.setAttribute('fill',i+1===r?accent:ink)));
        by('coords').textContent=hexLabel(key);
        by('elevation').replaceChildren();
        add(by('elevation'),'span','','hex').style.setProperty('--fill',colors[c.terrain]);
        by('elevation').append(data.terrain[c.terrain]);
        by('special').hidden=!c.special_terrain;
        if(c.special_terrain)by('special').textContent=special[c.special_terrain][0];
        const marker=by('occupant');
        marker.replaceChildren();
        if(c.token){
            symbol(marker,tokens[c.token][1]);
            marker.append(tokens[c.token][0]+(c.objective_number?' '+c.objective_number:''));
            if(c.objective_vp!=null)marker.append(' · '+c.objective_vp+' VP');
        }else marker.textContent='No token';
        refreshKeys();
        showRule(c.special_terrain);
    }
    if(!scenario.cells[selected])selected=data.objectives[0]?.[1]||'01-01';
    setPalette(scenario.palette);
    showRule(null);
    board.onpointermove=board.onpointerup=board.onpointercancel=board.onlostpointercapture=null;
    if(!editingMap){
        board.onpointerdown=e=>{
            const key=tileAt(e.clientX,e.clientY);
            if(key){filter=null;inspect(key);}
        };
        return;
    }
    function apply(key,layer,value) {
        const cells=scenario.cells,c=cells[key],previous=c[layer]??null;
        if (previous===value) {if(selected!==key)inspect(key);return;}
        if (layer==='token') {
            const count=Object.values(cells).filter(other=>other.token===value).length;
            if (value==='objective' && count>=data.maxObjectives) {notify('All '+data.maxObjectives+' Objectives are placed.'); return;}
            if (numbered(previous)) for (const [k,other] of Object.entries(cells)) {
                if(other.token===previous && other.objective_number>c.objective_number) {other.objective_number--; paintCell(k);}
            }
            delete c.objective_number;
            delete c.objective_vp;
            if (numbered(value)) c.objective_number=count+1;
        }
        if (value===null) delete c[layer]; else c[layer]=value;
        paintCell(key); inspect(key);
        if(layer==='token'){
            if(numbered(value))editorTab(true);
            else if(numbered(previous))updateMarkers();
        }
        if (layer==='token' && value) {
            const decal=pieces.get(key)[4];
            decal.querySelector('g')?.classList.add('placed');
            const ico=decal.querySelector('image');
            if(ico) svg(decal,'circle',{cx:Number(ico.getAttribute('x'))+12.5,cy:Number(ico.getAttribute('y'))+12.5,r:13,class:'puff'});
        }
    }
    const undo=by('undo'), redo=by('redo');
    function buttons(){undo.disabled=!past.length; redo.disabled=!future.length;}
    function remember(before){
        if(JSON.stringify(scenario.cells)===before)return;
        past.push(before);
        if(past.length>20)past.shift();
        future.length=0;
        buttons();
    }
    function restore(from,to){
        if (!from.length) return;
        to.push(JSON.stringify(scenario.cells)); scenario.cells=JSON.parse(from.pop());
        for (const key of pieces.keys()) paintCell(key);
        moving=null;
        inspect(selected); updateMarkers(); buttons();
    }
    undo.onclick=()=>restore(past,future); redo.onclick=()=>restore(future,past); buttons();
    board.oncontextmenu=e=>e.preventDefault();
    let layer,value;
    board.onpointerdown=e=>{
        if (pointer!==null || (e.button!==0 && e.button!==2)) return;
        const key=tileAt(e.clientX,e.clientY);
        if (!key) return;
        e.preventDefault();
        if(moving){moveMarker(e.button===2?moving:key);return;}
        board.setPointerCapture(e.pointerId); pointer=e.pointerId;
        layer=brush.layer; value=erasing||e.button===2 ? (layer==='terrain'?'ground':null) : brush.value;
        stroke=JSON.stringify(scenario.cells); last=[e.clientX,e.clientY]; apply(key,layer,value);
    };
    board.onpointermove=e=>{
        if (e.pointerId!==pointer || layer==='token') return;
        const dx=e.clientX-last[0],dy=e.clientY-last[1],steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)/5));
        for (let i=1;i<=steps;i++) {
            const key=tileAt(last[0]+dx*i/steps,last[1]+dy*i/steps);
            if (key) apply(key,layer,value);
        }
        last=[e.clientX,e.clientY];
    };
    board.onpointerup=board.onpointercancel=board.onlostpointercapture=e=>{
        if (e.pointerId!==pointer) return;
        remember(stroke);
        pointer=null; stroke=null; last=null; buttons();
    };
}
