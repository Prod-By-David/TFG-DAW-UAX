# Fase 1: compilar la aplicación Vue
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# Fase 2: servir los archivos compilados con Nginx (la imagen final no lleva Node)
FROM nginx:1.27-alpine
# Valores por defecto para docker-compose; en Render se sobrescriben
ENV PORT=80 BACKEND_URL=http://backend:8000
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
