# 只在 AnySites 项目类型是 Container 时才会用到（fishcareai.com 就是这样部署的）。
# 现在这个网站是 Static 项目：AnySites 直接提供 public/，不会构建这个镜像，
# 旧网址靠 public/ 里的即时跳转页处理（见 seo-fix/README.md）。
# AnySites 的构建机连不上 Docker Hub，所以用 ECR Public 上官方 Caddy 镜像的镜像源。
FROM public.ecr.aws/docker/library/caddy:2.11
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY seo-fix/rl_redirects.caddy /etc/caddy/rl_redirects.caddy
COPY public /srv
EXPOSE 3000
CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
