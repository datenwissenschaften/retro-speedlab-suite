FROM node:22.23.5-alpine AS build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
COPY src/retrospeedlab/games/collection.yaml /src/retrospeedlab/games/collection.yaml
RUN npm run build

FROM nginx:1.27.5-alpine
COPY deploy/stream/stream.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist/stream /usr/share/nginx/html
