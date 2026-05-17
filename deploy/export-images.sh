#!/bin/bash
set -e

echo "=== Keep Reading Docker 镜像导出脚本 ==="
echo ""

# 检查镜像是否存在
if ! docker image inspect keep-reading-agent:latest >/dev/null 2>&1; then
    echo "错误: keep-reading-agent:latest 镜像不存在"
    echo "请先执行: docker compose build"
    exit 1
fi

if ! docker image inspect keep-reading-web:latest >/dev/null 2>&1; then
    echo "错误: keep-reading-web:latest 镜像不存在"
    echo "请先执行: docker compose build"
    exit 1
fi

OUTPUT_DIR="$(dirname "$0")"
OUTPUT_FILE="$OUTPUT_DIR/keep-reading-images.tar"

echo "导出镜像到: $OUTPUT_FILE"
docker save keep-reading-agent:latest keep-reading-web:latest -o "$OUTPUT_FILE"

echo "压缩中..."
gzip -f "$OUTPUT_FILE"

echo ""
echo "导出完成: ${OUTPUT_FILE}.gz"
echo "文件大小: $(du -h ${OUTPUT_FILE}.gz | cut -f1)"
echo ""
echo "接下来请把整个 deploy/ 目录上传到 Linux 服务器："
echo "  scp -r deploy/ user@linux-server:/opt/"
