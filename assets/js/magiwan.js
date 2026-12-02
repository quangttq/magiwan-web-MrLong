(function(){
  var root=document.documentElement.getAttribute('data-root')||'';
  // Mobile menu
  var mb=document.querySelector('.menu-btn'),nav=document.querySelector('.nav');
  if(mb&&nav){mb.addEventListener('click',function(){var o=nav.classList.toggle('open');mb.setAttribute('aria-expanded',o);document.body.style.overflow=o?'hidden':''});
    nav.querySelectorAll('li.has>a').forEach(function(a){a.addEventListener('click',function(e){if(window.innerWidth<=1080){e.preventDefault();a.parentNode.classList.toggle('ex')}})});}
  // Audience tabs
  document.querySelectorAll('.aud-tabs button').forEach(function(b){b.addEventListener('click',function(){
    document.querySelectorAll('.aud-tabs button').forEach(function(x){x.setAttribute('aria-selected',x===b)});
    document.querySelectorAll('.aud-panel').forEach(function(p){p.classList.toggle('on',p.id===b.getAttribute('aria-controls'))});});});
  if(location.hash){var t=document.querySelector('.aud-tabs button[aria-controls="'+location.hash.slice(1)+'"]');if(t)t.click();}
  // Reveal
  if('IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{rootMargin:'0px 0px -8% 0px'});
    document.querySelectorAll('.rv').forEach(function(el){io.observe(el)});}else{document.querySelectorAll('.rv').forEach(function(el){el.classList.add('in')})}
  // Back to top
  var tt=document.querySelector('.totop');
  if(tt){window.addEventListener('scroll',function(){tt.classList.toggle('on',scrollY>600)},{passive:true});tt.addEventListener('click',function(){scrollTo({top:0,behavior:'smooth'})});}
  // Search
  var ov=document.querySelector('.search-ov'),inp=ov&&ov.querySelector('input'),res=ov&&ov.querySelector('.search-res'),loaded=false,sel=-1;
  function norm(s){return (s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d')}
  function load(cb){if(loaded||window.MGW_IDX){loaded=true;return cb()}var s=document.createElement('script');s.src=root+'assets/js/search-index.js';s.onload=function(){loaded=true;cb()};document.head.appendChild(s)}
  function open(){ov.classList.add('on');inp.focus();load(run)}
  function close(){ov.classList.remove('on')}
  function run(){var q=norm(inp.value.trim());sel=-1;if(!q){res.innerHTML='<div class="empty">Nhập từ khóa: camera, nhiệt độ, Dragonfly, bản tin…</div>';return}
    var terms=q.split(/\s+/),out=[];
    (window.MGW_IDX||[]).forEach(function(it){var h=it.n||(it.n=norm(it.t+' '+it.c+' '+it.x));var sc=0;for(var i=0;i<terms.length;i++){if(h.indexOf(terms[i])<0)return;sc+=norm(it.t).indexOf(terms[i])>=0?3:1}out.push([sc,it])});
    out.sort(function(a,b){return b[0]-a[0]});
    res.innerHTML=out.length?out.slice(0,40).map(function(o){return '<a href="'+root+o[1].u+'">'+o[1].t+'<small>'+o[1].c+(o[1].d?' · '+o[1].d:'')+'</small></a>'}).join(''):'<div class="empty">Không tìm thấy kết quả phù hợp.</div>';}
  if(ov){document.querySelectorAll('[data-search]').forEach(function(b){b.addEventListener('click',open)});
    ov.addEventListener('click',function(e){if(e.target===ov)close()});inp.addEventListener('input',run);
    document.addEventListener('keydown',function(e){if(e.key==='Escape')close();if((e.ctrlKey||e.metaKey)&&e.key==='k'){e.preventDefault();open()}
      if(ov.classList.contains('on')&&(e.key==='ArrowDown'||e.key==='ArrowUp'||e.key==='Enter')){var l=res.querySelectorAll('a');if(!l.length)return;
        if(e.key==='Enter'){if(sel>=0)l[sel].click();return}e.preventDefault();sel=(sel+(e.key==='ArrowDown'?1:-1)+l.length)%l.length;l.forEach(function(a,i){a.classList.toggle('sel',i===sel)});l[sel].scrollIntoView({block:'nearest'})}});}
})();

/* ===== Theme (sáng/tối) + Language (VI/EN) toggles ===== */
(function(){
  var d=document.documentElement,root=d.getAttribute('data-root')||'';
  function get(k){try{return localStorage.getItem(k)}catch(e){return null}}
  function set(k,v){try{localStorage.setItem(k,v)}catch(e){}}
  var cta=document.querySelector('.hdr-cta');if(!cta)return;
  var tb=document.createElement('button');tb.className='icon-btn tg';tb.type='button';
  var lb=document.createElement('button');lb.className='icon-btn tg';lb.type='button';
  var tools=cta.querySelector('.tools');if(tools){tools.appendChild(tb);tools.appendChild(lb)}else{var first=cta.querySelector('.btn')||cta.firstChild;cta.insertBefore(lb,first);cta.insertBefore(tb,lb)}
  var lang='vi';
  function T(vi,en){return lang==='en'?en:vi}
  function paintTheme(){var w=d.getAttribute('data-mode')==='warm';var fl=document.querySelector('.ftr img.lg');if(fl)fl.src=fl.getAttribute('src').replace(/logo-(dark|light|white)\.png/,w?'logo-white.png':'logo-light.png');tb.innerHTML='<span class="sw '+(w?'white':'warm')+'"></span>';
    var l=w?T('Chuyển sang nền trắng','Switch to white background'):T('Chuyển sang nền cam ấm','Switch to warm orange background');tb.setAttribute('aria-label',l);tb.title=l}
  function setTheme(m){d.setAttribute('data-mode',m);set('mgw-mode',m);paintTheme()}
  tb.addEventListener('click',function(){setTheme(d.getAttribute('data-mode')==='warm'?'light':'warm')});
  d.setAttribute('data-mode',get('mgw-mode')==='warm'?'warm':'light');

  /* Language */
  var orig=[],origAttr=[],origTitle=document.title,dict=null,note=null;
  var NUM=[[/^(\d+) bài viết$/,'$1 articles'],[/^(\d+) sản phẩm & bài viết$/,'$1 products & articles'],
    [/^Xem (\d+) giải pháp$/,'View $1 solutions'],[/^Tất cả (\d+) bài viết$/,'All $1 articles'],
    [/^Thông tin [Ss]ản phẩm ?:/,'Product information:']];
  function tr(s){var k=s.normalize('NFC').replace(/\s+/g,' ').trim();if(!k)return null;
    if(dict[k])return s.replace(s.trim(),dict[k]);
    for(var i=0;i<NUM.length;i++)if(NUM[i][0].test(k))return s.replace(s.trim(),k.replace(NUM[i][0],NUM[i][1]));return null}
  function walk(n){if(n.nodeType===3){var t=tr(n.nodeValue);if(t!==null){orig.push([n,n.nodeValue]);n.nodeValue=t}return}
    if(n.nodeType!==1||/^(SCRIPT|STYLE)$/.test(n.tagName)||n.classList.contains('prose')||n===tb||n===lb)return;
    ['placeholder','aria-label','title','alt'].forEach(function(a){var v=n.getAttribute(a);if(v){var t=tr(v);if(t!==null){origAttr.push([n,a,v]);n.setAttribute(a,t)}}});
    for(var c=n.firstChild;c;c=c.nextSibling)walk(c)}
  function apply(){if(lang==='en'){walk(document.body);var t=tr(document.title);if(t)document.title=t;d.lang='en';
      var pr=document.querySelector('.prose');if(pr&&!note){note=document.createElement('p');note.className='lang-note';
        note.textContent='This article is currently available in Vietnamese only. Navigation, headings and summaries are shown in English.';pr.insertBefore(note,pr.firstChild)}}
    else{orig.forEach(function(o){o[0].nodeValue=o[1]});origAttr.forEach(function(o){o[0].setAttribute(o[1],o[2])});orig=[];origAttr=[];
      document.title=origTitle;d.lang='vi';if(note){note.remove();note=null}}
    lb.innerHTML=lang==='en'?'<span class="off">VI</span><span class="on">EN</span>':'<span class="on">VI</span><span class="off">EN</span>';
    var l=lang==='en'?'Chuyển sang tiếng Việt':'Switch to English';lb.setAttribute('aria-label',l);lb.title=l;paintTheme()}
  function load(cb){if(dict)return cb();var s=document.createElement('script');s.src=root+'assets/js/i18n-en.js';
    s.onload=function(){dict=window.MGW_EN||{};cb()};s.onerror=function(){dict={};cb()};document.head.appendChild(s)}
  function setLang(l){lang=l;set('mgw-lang',l);if(l==='en')load(apply);else apply()}
  lb.addEventListener('click',function(){setLang(lang==='en'?'vi':'en')});
  if(get('mgw-lang')==='en')setLang('en');else apply();
})();
