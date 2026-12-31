/* V-PRO scroll fly-through: 2.5D zoom-through from the villa into real installs. No video. */
(function(){
  var sec=document.getElementById('fly');if(!sec)return;
  var cv=sec.querySelector('canvas'),ctx=cv.getContext('2d'),caps=[].slice.call(sec.querySelectorAll('.fcap')),bar=sec.querySelector('.fbar i'),tag=sec.querySelector('.ftag');
  var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var small=Math.min(screen.width,screen.height)<700;
  sec.classList.toggle('sm',small);
  var B=sec.getAttribute('data-src')||'img/';
  // scenes: file, focal point (fraction of image) the camera dives into on exit
  var S=[
    {f:'glide',fx:.48,fy:.50,ext:1,seq:64,w:2.2,h:.8},
    {f:'s4',fx:.46,fy:.17},
    {f:'s1',fx:.55,fy:.30},
    (small?{f:'r3',fx:.45,fy:.45}:{f:'s2',fx:.42,fy:.52}),
    {f:'s6',fx:.51,fy:.45},
    {f:'s3',fx:.49,fy:.42},
    {f:'villa',fx:.445,fy:.553,ext:1,out:1}
  ];
  var imgs={},loaded=false;
  var seq=[],seqDir=B+'fly-glide-'+(small?'m':'d')+'/';
  function loadSeq(n){var order=[],i,st;for(st=8;st>=1;st=st>>1)for(i=0;i<n;i+=st)if(order.indexOf(i)<0)order.push(i);
    order.forEach(function(i){var im=new Image();im.decoding='async';im.src=seqDir+('00'+(i+1)).slice(-3)+'.webp';im.onload=function(){im.ok=1;req()};seq[i]=im;});}
  function frameAt(k){k=Math.round(k);for(var d=0;d<seq.length;d++){var a=seq[k-d],b=seq[k+d];if(a&&a.ok)return a;if(b&&b.ok)return b}return null}
  function load(){if(loaded)return;loaded=true;
    loadSeq(S[0].seq);
    S.forEach(function(s){if(s.seq||imgs[s.f])return;var im=new Image();im.decoding='async';
      im.src=B+(s.f==='villa'?(small?'fly-villa-900.webp':'fly-villa-1920.webp'):'fly-'+s.f+(small?'-900.webp':'-1500.webp'));
      im.onload=function(){im.ok=1;req()};imgs[s.f]=im;});}
  new IntersectionObserver(function(e){if(e[0].isIntersecting)load()},{rootMargin:'1600px 0px'}).observe(sec);

  var W=0,H=0,dpr=1,off=document.createElement('canvas'),octx=off.getContext('2d');
  function size(){dpr=Math.min(devicePixelRatio||1,small?2:1.5);W=cv.clientWidth;H=cv.clientHeight;
    cv.width=off.width=Math.round(W*dpr);cv.height=off.height=Math.round(H*dpr);req()}
  addEventListener('resize',size);

  function cl(x,a,b){return x<a?a:x>b?b:x}
  function ease(t){t=cl(t,0,1);return t*t*(3-2*t)}
  function eio(t){t=cl(t,0,1);return t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2}
  // draw image at zoom z (1 = cover), centered on image point (cx,cy) clamped so edges never show when z>=1
  function draw(c,im,z,cx,cy,alpha,light){
    if(!im||!im.ok)return;var w=W*dpr,h=H*dpr,iw=im.naturalWidth,ih=im.naturalHeight;
    var s=Math.max(w/iw,h/ih)*z,dw=iw*s,dh=ih*s;
    var px=cx*dw,py=cy*dh;
    if(z>=1){px=cl(px,w/2,dw-w/2);py=cl(py,h/2,dh-h/2)}
    c.globalAlpha=alpha;c.drawImage(im,w/2-px,h/2-py,dw,dh);
    if(light<1){c.globalAlpha=alpha*(1-light)*.6;c.fillStyle='#04060a';c.fillRect(0,0,w,h)}
    c.globalAlpha=1;
  }
  // camera center: from a resting frame toward the focal point as the camera dives in
  function cam(s,k){return [.5+(s.fx-.5)*k,.5+(s.fy-.5)*k]}
  var N=S.length-1,WT=S.slice(0,N).map(function(s){return s.w||1}),TW=WT.reduce(function(x,y){return x+y},0);
  function render(p){
    var w=W*dpr,h=H*dpr;ctx.globalCompositeOperation='source-over';ctx.fillStyle='#05070c';ctx.fillRect(0,0,w,h);
    // timeline: scene i holds on [i, i+.55], dives on [i+.55, i+1]
    var t=p*TW,i=0;while(i<N-1&&t>=WT[i])t-=WT[i++];var u=cl(t/WT[i],0,1),a=S[i],b=S[i+1],HD=a.h||.55;
    var hold=cl(u/HD,0,1),dive=cl((u-HD)/(1-HD),0,1);
    var ia=a.seq?frameAt(hold*(a.seq-1)):imgs[a.f];
    var la=a.ext?1:ease(hold*3); // lights dim up as you arrive
    if(reduce){
      draw(ctx,ia,1.05,a.fx,a.fy,1,1);if(dive>0)draw(ctx,imgs[b.f],1.05,b.fx,b.fy,ease(dive),1);
      return caption(p,i,u);
    }
    if(b.out){
      // pull back out of the house: interior shrinks away while the villa settles
      var e=eio(dive),zA=(1+.08*hold)*(1+3*e),c=cam(a,1);
      var zB=1.9-.9*ease(dive*1.15),cb=cam(b,cl(1-ease(dive*1.15),0,1));
      draw(ctx,imgs[b.f],zB,cb[0],cb[1],1,1);
      draw(ctx,ia,zA,c[0],c[1],1-ease(dive*1.6),la);
      return caption(p,i,u);
    }
    var e=eio(dive),zA=(a.seq?1:1+.08*hold)*Math.pow(a.ext?9:6,e),ca=a.seq?cam(a,e):cam(a,ease(hold*.4+e));
    draw(ctx,ia,zA,ca[0],ca[1],1,la);
    if(dive>.35){
      var v=cl((dive-.35)/.65,0,1),zb=.32+.68*eio(v);
      // next scene grows out of the focal point, feathered so no hard edge shows
      octx.globalCompositeOperation='source-over';octx.clearRect(0,0,w,h);
      draw(octx,imgs[b.f],zb,.5,.5,1,0);
      octx.globalCompositeOperation='destination-in';
      var r=Math.max(w,h)*(.18+.9*eio(v)),g=octx.createRadialGradient(w/2,h/2,r*.35,w/2,h/2,r);
      g.addColorStop(0,'rgba(0,0,0,1)');g.addColorStop(1,'rgba(0,0,0,0)');octx.fillStyle=g;octx.fillRect(0,0,w,h);
      ctx.globalAlpha=ease(v*1.6);ctx.drawImage(off,0,0);ctx.globalAlpha=1;
    }
    caption(p,i,u);
  }
  var cur=-1;
  function caption(p,i,u){
    var k=u<(S[i].h||.55)+.07?i:i+1;   // caption switches during the dive
    if(k!==cur){cur=k;if(tag)tag.style.opacity=(k>0&&k<N)?1:0;caps.forEach(function(c,j){c.classList.toggle('on',j===k)})}
    if(bar)bar.style.transform='scaleX('+p.toFixed(4)+')';
  }
  var raf=0,last=-1;
  function frame(){raf=0;var r=sec.getBoundingClientRect(),span=r.height-innerHeight;
    var p=cl(-r.top/span,0,1);if(Math.abs(p-last)<1e-4&&last>=0&&!dirty)return;last=p;dirty=0;render(p)}
  var dirty=1;function req(){dirty=1;if(!raf)raf=requestAnimationFrame(frame)}
  addEventListener('scroll',function(){if(!raf)raf=requestAnimationFrame(frame)},{passive:true});
  size();
})();
