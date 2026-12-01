package com.locadoradiscos.dto;

public record UsuarioResponse(
        Long id,
        String usuario,
        String nome,
        String perfil
) {}
