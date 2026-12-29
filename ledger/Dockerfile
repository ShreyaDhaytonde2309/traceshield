FROM node:24-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npx hardhat build
CMD ["sh", "-c", "cp artifacts/contracts/AlertRegistry.sol/AlertRegistry.json /ledger/ && exec npx hardhat node --hostname 0.0.0.0"]
