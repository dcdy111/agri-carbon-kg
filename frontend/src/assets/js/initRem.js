// Responsive font size based on window width
(function() {
  function setFontSize() {
    var whei = window.innerWidth;
    document.documentElement.style.fontSize = (whei / 20) + 'px';
  }
  
  setFontSize();
  window.addEventListener('resize', setFontSize);
})();
