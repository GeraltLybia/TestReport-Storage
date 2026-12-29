SHIM = (
    b"<script>(function(){function shim(){var s={};var o={getItem:function(k){"
    b"return Object.prototype.hasOwnProperty.call(s,k)?s[k]:null},setItem:function(k,v){"
    b"s[k]=String(v)},removeItem:function(k){delete s[k]},clear:function(){s={}},"
    b"key:function(i){return Object.keys(s)[i]||null}};"
    b"Object.defineProperty(o,'length',{get:function(){return Object.keys(s).length}});"
    b"return o}function install(n,o){try{Object.defineProperty(window,n,"
    b"{value:o,configurable:true,writable:true})}catch(e){try{window[n]=o}catch(e2){}}}"
    b"install('localStorage',shim());install('sessionStorage',shim())})();</script>"
)
