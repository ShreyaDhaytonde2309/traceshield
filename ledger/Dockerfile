FROM node:24-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
CMD ["npx", "hardhat", "node", "--hostname", "0.0.0.0"]
