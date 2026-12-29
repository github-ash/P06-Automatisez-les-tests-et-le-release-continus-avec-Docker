FROM eclipse-temurin:21-jdk AS build

WORKDIR /workspace

COPY . .
RUN chmod +x ./gradlew && ./gradlew clean test bootWar --no-daemon

FROM eclipse-temurin:21-jre

WORKDIR /app
COPY --from=build /workspace/build/libs/*.war /app/app.war

EXPOSE 8080

ENTRYPOINT ["java", "-jar", "/app/app.war"]
