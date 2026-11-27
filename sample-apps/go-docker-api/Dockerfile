FROM golang:1.23 AS build
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 go build -o /api

FROM gcr.io/distroless/static
COPY --from=build /api /api
ENV PORT=8080
CMD ["/api"]
