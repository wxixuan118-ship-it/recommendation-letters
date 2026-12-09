# AnySites 在每次推送 main 后构建并运行这个镜像（fishcareai.com 用的是同样的部署方式）。
# AnySites 的构建机连不上 Docker Hub，所以用 ECR Public 上官方 Caddy 镜像的镜像源。
FROM public.ecr.aws/docker/library/caddy:2.11
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY seo-fix/rl_redirects.caddy /etc/caddy/rl_redirects.caddy
COPY public /srv
EXPOSE 3000
CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
