package com.locadoradiscos.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import java.nio.file.Path;

@Configuration
public class CoverArtConfiguration implements WebMvcConfigurer {

    @Value("${app.covers.directory:./covers}")
    private String coversDirectory;

    @Override
    public void addResourceHandlers(ResourceHandlerRegistry registry) {
        String location = Path.of(coversDirectory).toAbsolutePath().normalize().toUri().toString();
        registry.addResourceHandler("/covers/**").addResourceLocations(location);
    }
}
