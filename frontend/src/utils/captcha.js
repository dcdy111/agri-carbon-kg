class Verification {
  /**
   * @param {HTMLCanvasElement} canvas 登录页传入的 canvas，避免 getElementById 与其它页面冲突
   */
  constructor(canvas) {
    this.canvas = canvas;
    if (!this.canvas || !this.canvas.getContext) {
      throw new Error("Verification: invalid canvas element");
    }
    this.ctx = this.canvas.getContext("2d");
    this.width = this.canvas.width;
    this.height = this.canvas.height;
    this.code = "";
    this.charArr = this.getCharArr();
  }

  init() {
    if (!this.canvas || !this.ctx) return;
    this.width = this.canvas.width;
    this.height = this.canvas.height;
    this.ctx.setTransform(1, 0, 0, 1, 0, 0);
    this.clear();
    this.drawText();
    this.drawLine();
    this.drawDot();
  }
  // 检测验证码是否符合???
  // 获取0-9和a-Z所有的字符
  getCharArr() {
    let charArr = [];
    for (let i = 0; i < 10; i++) {
      charArr.push(i);
    }
    for (let i = 65; i < 123; i++) {
      // ascall码91到96是其他符号，去掉
      if (i < 91 || i > 96) {
        charArr.push(String.fromCharCode(i));
      }
    }
    return charArr;
  }
  clear() {
    this.ctx.fillStyle = "#f0f2f5";
    this.ctx.fillRect(0, 0, this.width, this.height);
  }

  drawText() {
    const length = this.charArr.length;
    this.ctx.font =
      'bold 22px "Microsoft YaHei", "PingFang SC", SimSun, Arial, sans-serif';
    this.ctx.textBaseline = "middle";
    this.code = "";
    const step = Math.max(18, Math.floor((this.width - 24) / 4));
    for (let i = 0; i < 4; i++) {
      const index = Math.floor(Math.random() * length);
      const ch = String(this.charArr[index]);
      this.code += ch.toLowerCase();
      const x = 12 + i * step;
      const y = this.height / 2 + (Math.random() * 6 - 3);
      const angle = (Math.random() - 0.5) * 0.5;
      this.ctx.save();
      this.ctx.translate(x, y);
      this.ctx.rotate(angle);
      this.ctx.fillStyle = this.getRandomDarkColor();
      this.ctx.fillText(ch, 0, 0);
      this.ctx.restore();
    }
  }
  // 画干扰线
  drawLine() {
    for (let i = 0; i < 4; i++) {
      this.ctx.beginPath();
      this.ctx.moveTo(Math.random() * this.width, Math.random() * this.height);
      this.ctx.lineTo(Math.random() * this.width, Math.random() * this.height);
      this.ctx.strokeStyle = this.getRandomDarkColor(0.45);
      this.ctx.stroke();
    }
  }
  // 画干扰点
  drawDot() {
    for (let i = 0; i < 20; i++) {
      this.ctx.beginPath();
      this.ctx.arc(
        Math.random() * this.width,
        Math.random() * this.height,
        1,
        0,
        2 * Math.PI
      );
      this.ctx.fillStyle = this.getRandomDarkColor(0.35);
      this.ctx.fill();
    }
  }

  /** 偏深色，保证在浅灰底上可见；alpha 用于线与点略淡 */
  getRandomDarkColor(alpha = 1) {
    const r = Math.floor(Math.random() * 120);
    const g = Math.floor(Math.random() * 120);
    const b = Math.floor(Math.random() * 120);
    return alpha >= 1
      ? `rgb(${r},${g},${b})`
      : `rgba(${r},${g},${b},${alpha})`;
  }
}

// new Verification();

export default Verification

