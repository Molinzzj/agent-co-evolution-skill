# `<服务名称>` 运维档案

> 最后核验日期：YYYY-MM-DD

## 1. 部署路径与配置边界
- **Compose / 配置目录**：`<远端目录>`
- **凭据位置（零明文）**：`<远端 .env 路径>`（变量名：`<VAR_NAME>`）
- **端口与网络**：`<仅写逻辑架构与端口，不写入真实公网域名或私人 IP>`

## 2. 常用运维与校验命令
```bash
# 查看状态与近期日志
ssh <host-alias> "docker ps --filter name=<service> && docker logs --tail 30 <service>"
```

## 3. 已知坑点与回滚方案
- `<记录实测踩坑与备份还原路径>`
