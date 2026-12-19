FROM node:24-slim AS build
WORKDIR /app
COPY package*.json ./
RUN --mount=type=secret,id=ca,target=/run/ca.crt if [ -f /run/ca.crt ]; then export NODE_EXTRA_CA_CERTS=/run/ca.crt; fi; npm ci
COPY src src
COPY public public
COPY index.html site.json tsconfig.json vite.config.ts ./
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/run/ca.crt if [ -f /run/ca.crt ]; then export PIP_CERT=/run/ca.crt; fi; pip install --no-cache-dir -r requirements.txt
COPY server server
COPY bot bot
COPY --from=build /app/dist dist
RUN chmod -R a+rX /app
USER 65534
CMD ["uvicorn","server.app:app","--host","0.0.0.0","--port","8100"]
