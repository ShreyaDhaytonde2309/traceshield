FROM node:24-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202
WORKDIR /app
RUN mkdir /ledger && chown node:node /app /ledger
USER node
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci --ignore-scripts
COPY --chown=node:node . .
RUN npx hardhat build
CMD ["sh", "-c", "cp artifacts/contracts/AlertRegistry.sol/AlertRegistry.json /ledger/ && exec npx hardhat node --hostname 0.0.0.0"]
