#!/bin/bash
echo '=== AVATAR ==='
docker exec ai-consultant-avatar curl -sf -o /dev/null -w 'GET / => %{http_code}\n' http://localhost:8001/
docker exec ai-consultant-avatar curl -sf -o /dev/null -w 'GET /api/v1/health/ => %{http_code}\n' http://localhost:8001/api/v1/health/
docker exec ai-consultant-avatar curl -sf -o /dev/null -w 'GET /api/v1/health => %{http_code}\n' http://localhost:8001/api/v1/health
docker exec ai-consultant-avatar curl -sf -o /dev/null -w 'GET /api/health => %{http_code}\n' http://localhost:8001/api/health
docker exec ai-consultant-avatar curl -sf -o /dev/null -w 'GET /api/v1/health/live => %{http_code}\n' http://localhost:8001/api/v1/health/live
echo
echo '=== NGINX ==='
docker exec ai-consultant-nginx wget -qO- --tries=1 http://localhost/ 2>&1 | head -c 200
echo
docker exec ai-consultant-nginx wget -qO- --tries=1 http://localhost/health 2>&1 | head -c 200
echo
echo '=== CHROMADB ==='
docker exec ai-consultant-chromadb sh -c 'ls /usr/bin | grep -E "curl|wget|ps|nc"'
echo
echo '=== FRONTEND ==='
docker exec ai-consultant-frontend sh -c 'ls /usr/bin | grep -E "curl|wget"'
docker exec ai-consultant-frontend wget -qO- --tries=1 http://localhost:3000/ 2>&1 | head -c 200
