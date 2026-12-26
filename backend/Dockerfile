ARG RUNTIME_IMAGE=eclipse-temurin:21.0.8_9-jre-alpine
# Build first: mvn -B -f backend/pom.xml clean verify (Java 21).
FROM ${RUNTIME_IMAGE}
WORKDIR /app
COPY target/loopback-security-lab.jar /app/app.jar
EXPOSE 8080
USER 10001:10001
ENTRYPOINT ["java", "-Xms32m", "-Xmx192m", "-XX:MaxMetaspaceSize=128m", "-XX:ActiveProcessorCount=2", "-jar", "/app/app.jar"]
