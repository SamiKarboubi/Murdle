# ---- build the React app -------------------------------------------------
FROM node:22-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .
# "/" = talk to the backend through this same nginx (see nginx.conf.template).
ARG VITE_API_URL=/
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# ---- serve it --------------------------------------------------------------
FROM nginx:1.27-alpine

# Where nginx forwards /api, /ws, /admin, /static and /media.
ENV BACKEND_URL=http://backend:8000

COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
