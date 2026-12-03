FROM node:22-bookworm-slim
WORKDIR /app/frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend ./
COPY contracts /app/contracts
EXPOSE 3000
CMD ["npm","run","dev","--","--hostname","0.0.0.0"]
