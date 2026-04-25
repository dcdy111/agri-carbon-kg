# Agri-Carbon-KG Environment Setup
# 智禾碳枢 - 农业碳汇智能分析平台

## 环境要求

### Python 环境
- Python >= 3.8
- 虚拟环境: `venv/`

### Node.js 环境 (通过 Volta 管理)
- Node.js 18.20.8
- npm >= 8.0.0

## 快速启动

### 1. 激活虚拟环境 (Windows)
```bash
.\venv\Scripts\activate
```

### 2. 前端启动
```bash
cd frontend
npm install
npm run serve
```

### 3. 后端启动 (需要 JDK 21)
```bash
cd backend
gradlew bootRun
```

默认后端端口为 `8888`。

### 4. ML 模块
```bash
cd backend/ml/regional-co2-prediction
..\..\..\venv\Scripts\python train.py
```

## 镜像源配置

### PyPI (腾讯云)
- 配置文件: `C:\Users\LEGION\AppData\Roaming\pip\pip.ini`

### npm (阿里镜像)
```bash
npm config set registry https://registry.npmmirror.com
```

## Volta Node.js 版本

项目使用 Volta 管理 Node.js 版本，自动切换到 package.json 中指定的版本:
- Node.js: 18.20.8
