FROM mcr.microsoft.com/dotnet/sdk:9.0-alpine AS build
WORKDIR /src
COPY services/clo-engine-service-dotnet/Qt06CloEngine.csproj services/clo-engine-service-dotnet/
RUN dotnet restore services/clo-engine-service-dotnet/Qt06CloEngine.csproj
COPY services/clo-engine-service-dotnet services/clo-engine-service-dotnet
RUN dotnet publish services/clo-engine-service-dotnet/Qt06CloEngine.csproj -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:9.0-alpine AS final
WORKDIR /app
ENV ASPNETCORE_URLS=http://+:8002
ENV QT06_PRESETS_PATH=/app/builtin_course_presets.json
COPY --from=build /app/publish ./
COPY services/shared/builtin_course_presets.json /app/builtin_course_presets.json
EXPOSE 8002
ENTRYPOINT ["dotnet", "Qt06CloEngine.dll"]
