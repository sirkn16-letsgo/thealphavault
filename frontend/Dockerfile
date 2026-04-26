FROM node:20-alpine

WORKDIR /app

# Install deps in a separate layer so they're cached
COPY package.json ./
RUN npm install

# App source
COPY . .

EXPOSE 3000

# docker-compose overrides this with `npm run dev` for local dev
CMD ["npm", "run", "build"]
