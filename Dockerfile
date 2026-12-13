# 루트가 아닌 사용자(nginx)로 실행되는 이미지. 포트는 8080
FROM nginxinc/nginx-unprivileged:1.31-alpine

LABEL org.opencontainers.image.source="https://github.com/proteinJ/stock-snap"

COPY site/ /usr/share/nginx/html/
# Pages 배포(deploy.yml)와 같이 DORA 지표 JSON을 사이트 옆에 둔다
COPY metrics/dora.json /usr/share/nginx/html/dora.json

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD wget -q --spider http://127.0.0.1:8080/ || exit 1
