
/* salawat loop: while no audio is playing (lesson audio, clips or page with no audio), play the short salawat every 30 seconds. Lesson audio that is playing is never interrupted. Goes through the single clip queue. */
(function(){try{if(window.__salLoop)return;window.__salLoop=1;
var P=HTMLMediaElement.prototype,prev=P.play,on=[],base='';
try{var sc=[].slice.call(document.scripts).filter(function(x){return /assets\/app\.js/.test(x.src)})[0];base=sc.src.replace(/app\.js.*$/,'')}catch(e){}
if(!base)return;
function rm(e){var i=on.indexOf(e);if(i>-1)on.splice(i,1)}
function add(e){if(on.indexOf(e)<0)on.push(e)}
P.play=function(){var e=this;try{if(!e.__sl){e.__sl=1;['pause','ended','emptied','error'].forEach(function(n){e.addEventListener(n,function(){rm(e)})});['playing'].forEach(function(n){e.addEventListener(n,function(){add(e)})})}}catch(x){}return prev.apply(this,arguments)};
function busy(){for(var i=on.length-1;i>=0;i--){var e=on[i];if(!e||e.paused||e.ended)on.splice(i,1)}return on.length>0}
var z=null;
setInterval(function(){try{if(document.visibilityState==='hidden')return;if(busy())return;if(!z){z=new Audio(base+'salawat.mp3');z.preload='auto'}z.currentTime=0;var q=z.play();if(q&&q.catch)q.catch(function(){})}catch(e){}},60000);
}catch(e){}})();
