# Keep Reading Docker 部署指南

## 快速开始

### 1. 在 Mac（开发机）构建并导出镜像

```bash
cd /Users/wuzh/Documents/code/works/keep-reading

# 构建镜像
docker compose build

# 导出镜像（生成 deploy/keep-reading-images.tar.gz）
cd deploy
chmod +x export-images.sh
./export-images.sh
```

### 2. 上传到 Linux 服务器

```bash
# 把整个 deploy 目录传到服务器
scp -r deploy/ root@your-linux-server:/opt/
```

### 3. 在 Linux 服务器部署

```bash
ssh root@your-linux-server
cd /opt/deploy

# 创建环境变量文件
cp .env.example .env
vim .env   # 填入 LLM_API_KEY

# 执行部署脚本
chmod +x deploy.sh
./deploy.sh
```

## 数据存在哪里

现在使用 **Docker Named Volume**，不需要手动创建 `./data` `./papers`：

| 类型 | 路径 | 说明 |
|------|------|------|
| 数据库 | `kr-data:/app/data` | SQLite 文件，自动创建 |
| 论文 PDF | `kr-papers:/app/papers` | 下载的论文，自动创建 |

在 Linux 上，volume 实际存储在：
```
/var/lib/docker/volumes/deploy_kr-data/_data/keep_reading.db
/var/lib/docker/volumes/deploy_kr-papers/_data/
```

### 备份数据

```bash
# 备份数据库
docker cp kr-agent:/app/data/keep_reading.db ./backup-$(date +%Y%m%d).db

# 备份论文
docker cp kr-agent:/app/papers ./papers-backup
```

### 恢复数据

```bash
# 恢复数据库
docker cp ./backup-20260101.db kr-agent:/app/data/keep_reading.db

# 恢复论文
docker cp ./papers-backup/. kr-agent:/app/papers/
```

## 跨架构部署（ARM Mac → AMD64 Linux）

如果你从 Apple Silicon Mac（ARM64）迁移到 Linux 服务器（AMD64），**不要导出镜像**，直接在 Linux 上构建：

```bash
# 在 Linux 服务器上
git clone <your-repo> keep-reading
cd keep-reading/apps/agent
docker build -t keep-reading-agent:latest .
cd ../web
docker build -t keep-reading-web:latest .
cd ../../deploy
docker compose -f docker-compose.prod.yml up -d
```

或者使用 Docker Buildx 构建多平台镜像：

```bash
# 在 Mac 上构建双平台镜像并推送到 Docker Hub
docker buildx create --use
docker buildx build --platform linux/amd64,linux/arm64 \
  -t yourname/keep-reading-agent:latest --push ./apps/agent
docker buildx build --platform linux/amd64,linux/arm64 \
  -t yourname/keep-reading-web:latest --push ./apps/web

# 在 Linux 上直接拉取运行
docker pull yourname/keep-reading-agent:latest
docker pull yourname/keep-reading-web:latest
```

## 常见问题

**Q: 端口 80 被占用了怎么办？**
```yaml
# docker-compose.prod.yml
ports:
  - "8080:80"   # 改成 8080
```

**Q: 怎么查看服务日志？**
```bash
docker compose -f docker-compose.prod.yml logs -f agent
docker compose -f docker-compose.prod.yml logs -f web
```

**Q: 怎么更新版本？**
```bash
# 重新 build + export + 上传到 Linux
docker compose build
cd deploy && ./export-images.sh
# 然后重复 scp + ./deploy.sh
```
