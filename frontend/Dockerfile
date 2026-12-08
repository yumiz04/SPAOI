FROM node:24-alpine

WORKDIR /app

# Primero las dependencias para aprovechar la caché de capas.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173

# Servidor de desarrollo de Vite escuchando en todas las interfaces
# (`host: true` y puerto 5173 en vite.config.ts).
CMD ["npm", "run", "dev"]
