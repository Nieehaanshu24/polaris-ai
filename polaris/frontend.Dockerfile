FROM node:20-alpine as build

WORKDIR /app
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install

COPY frontend/ .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html

# Replace default nginx config if routing is needed, but for simple React SPA this works for index
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
