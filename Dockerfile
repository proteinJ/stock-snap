FROM nginx:1.28-alpine

LABEL org.opencontainers.image.source="https://github.com/proteinJ/stock-snap"

COPY site/ /usr/share/nginx/html/
# Pages 배포(deploy.yml)와 같이 DORA 지표 JSON을 사이트 옆에 둔다
COPY metrics/dora.json /usr/share/nginx/html/dora.json

EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -q --spider http://127.0.0.1/ || exit 1
