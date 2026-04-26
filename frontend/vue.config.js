/**
 * 开发：VUE_APP_API_BASE 为空时，请求发到当前 dev-server 端口，由下面 proxy 转发到 Spring Boot，避免浏览器跨域拦截。
 * 后端地址可通过环境变量覆盖：VUE_APP_PROXY_TARGET=http://127.0.0.1:8888
 */
const proxyTarget = process.env.VUE_APP_PROXY_TARGET || 'http://127.0.0.1:8888'

const backendProxy = {
  target: proxyTarget,
  changeOrigin: true,
  ws: true
}

module.exports = {
  publicPath: './',
  outputDir: 'dist',
  assetsDir: 'static',
  lintOnSave: false,
  productionSourceMap: false,
  devServer: {
    port: 8080,
    // 与前端 axios 路径一致（含旧版无前缀路径）
    proxy: {
      '/api': backendProxy,
      '/crop': backendProxy,
      '/crops': backendProxy,
      '/carbon': backendProxy,
      '/knowledge': backendProxy,
      '/relation': backendProxy,
      '/path': backendProxy,
      '/qa': backendProxy,
      '/prediction': backendProxy,
      '/agent': backendProxy
    }
  }
}
