FROM node:20-alpine

WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .

# Pass environment variables to build
ARG VITE_API_HOST
ENV VITE_API_HOST=$VITE_API_HOST

RUN npm run build

CMD ["npx", "vite", "preview", "--host", "0.0.0.0", "--port", "5173"]
