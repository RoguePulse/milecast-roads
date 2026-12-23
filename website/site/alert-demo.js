(function(){
var scr=document.getElementById('wdScr'),cur=null,btns=document.querySelectorAll('.wd-btn');
function play(k,btn){
  if(cur){cur.pause();cur=null}
  btns.forEach(function(b){b.classList.remove('wd-playing')});
  scr.classList.toggle('wd-on-sev',k==='storm');
  try{navigator.vibrate&&navigator.vibrate(k==='tornado'?[400,150,400,150,400]:[200])}catch(e){}
  cur=new Audio('/sounds/'+k+'.mp3');btn.classList.add('wd-playing');
  cur.onended=function(){btn.classList.remove('wd-playing')};
  cur.play().catch(function(){btn.classList.remove('wd-playing')});
}
btns.forEach(function(b){b.addEventListener('click',function(){play(b.getAttribute('data-k'),b)})});
})();
