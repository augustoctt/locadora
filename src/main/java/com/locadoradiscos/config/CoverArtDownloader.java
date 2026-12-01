package com.locadoradiscos.config;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.locadoradiscos.entity.Disco;
import com.locadoradiscos.repository.DiscoRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.List;

@Component
public class CoverArtDownloader {

    private final DiscoRepository discoRepository;
    private final ObjectMapper objectMapper;
    private final HttpClient httpClient = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(5))
            .followRedirects(HttpClient.Redirect.NORMAL)
            .build();

    @Value("${app.covers.directory:./covers}")
    private String coversDirectory;

    public CoverArtDownloader(DiscoRepository discoRepository, ObjectMapper objectMapper) {
        this.discoRepository = discoRepository;
        this.objectMapper = objectMapper;
    }

    @EventListener(ApplicationReadyEvent.class)
    public void downloadMissingCovers() {
        Thread downloader = new Thread(() -> {
            try {
                Files.createDirectories(Path.of(coversDirectory));
                List<Disco> discos = discoRepository.findAll();
                for (Disco disco : discos) {
                    if (Thread.currentThread().isInterrupted()) return;
                    downloadCover(disco);
                }
            } catch (IOException e) {
                System.err.println("Não foi possível preparar a pasta de capas: " + e.getMessage());
            }
        }, "cover-art-downloader");
        downloader.start();
    }

    private void downloadCover(Disco disco) {
        Path target = Path.of(coversDirectory, "cover-" + disco.getId() + ".jpg");
        if (Files.exists(target)) {
            savePathIfNeeded(disco);
            return;
        }
        try {
            String query = URI.create("https://musicbrainz.org/ws/2/release/?query="
                    + java.net.URLEncoder.encode("release:\"" + disco.getTitulo() + "\" AND artist:\"" + disco.getArtista() + "\"",
                    java.nio.charset.StandardCharsets.UTF_8) + "&fmt=json&limit=1").toString();
            HttpRequest search = HttpRequest.newBuilder(URI.create(query))
                    .header("User-Agent", "LocadoraDiscos/1.0 (local catalog)")
                    .timeout(Duration.ofSeconds(8)).GET().build();
            JsonNode release = objectMapper.readTree(httpClient.send(search, HttpResponse.BodyHandlers.ofString()).body())
                    .path("releases").path(0);
            String mbid = release.path("id").asText("");
            if (mbid.isBlank()) return;

            HttpRequest cover = HttpRequest.newBuilder(URI.create(
                    "https://coverartarchive.org/release/" + mbid + "/front-500"))
                    .timeout(Duration.ofSeconds(10)).GET().build();
            HttpResponse<byte[]> response = httpClient.send(cover, HttpResponse.BodyHandlers.ofByteArray());
            if (response.statusCode() == 200 && response.body().length > 0) {
                Files.write(target, response.body());
                savePathIfNeeded(disco);
            }
        } catch (Exception e) {
            System.err.println("Capa não disponível para '" + disco.getTitulo() + "': " + e.getMessage());
        }
    }

    private void savePathIfNeeded(Disco disco) {
        String path = "/covers/cover-" + disco.getId() + ".jpg";
        if (!path.equals(disco.getCapaUrl())) {
            disco.setCapaUrl(path);
            discoRepository.save(disco);
        }
    }
}
