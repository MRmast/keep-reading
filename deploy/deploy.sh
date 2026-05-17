#!/bin/bash
set -e

cd "$(dirname "$0")"

echo "=== Keep Reading Linux 部署脚本 ==="
echo ""

# 检查依赖
if ! command -v docker >/dev/null 2>&1; then
    echo "错误: Docker 未安装"
    echo "安装命令: curl -fsSL https://get.docker.com | sh"
    exit 1
fi

if ! command -v docker compose >/dev/null 2>&1; then
    echo "错误: Docker Compose 未安装"
    exit 1
fi

# 检查 .env
if [ ! -f ".env" ]; then
    echo "警告: .env 文件不存在，使用 .env.example 创建"
    if [ ! -f ".env.example" ]; then
        echo "错误: .env.example 也不存在"
        exit 1
    fi
    cp .env.example .env
    echo "请编辑 .env 文件，填入 LLM_API_KEY 等配置"
    exit 1
fi

# 检查镜像文件
if [ -f "keep-reading-images.tar.gz" ]; then
    echo "发现镜像压缩包，正在解压..."
    gunzip -k keep-reading-images.tar.gz 2>/dev/null || true
fi

if [ -f "keep-reading-images.tar" ]; then
    echo "导入 Docker 镜像..."
    docker load -i keep-reading-images.tar
    rm -f keep-reading-images.tar
else
    echo "警告: 未找到 keep-reading-images.tar，假设镜像已存在"
fi

# 启动
echo ""
echo "启动服务..."
docker compose -f docker-compose.prod.yml up -d

echo ""
echo "=== 部署完成 ==="
echo "前端: http://$(hostname -I | awk '{print $1}'):80"
echo "API:  http://$(hostname -I | awk '{print $1}'):8000/api"
echo ""
echo "查看日志: docker compose -f docker-compose.prod.yml logs -f"
echo "停止服务: docker compose -f docker-compose.prod.yml down"
