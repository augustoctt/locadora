package com.locadoradiscos.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record ClienteRequest(
        @NotBlank(message = "O nome é obrigatório") String nome,
        @NotBlank(message = "O e-mail é obrigatório")
        @Email(message = "E-mail em formato inválido") String email,
        @Size(min = 12, message = "A senha deve ter pelo menos 12 caracteres") String senha
) {}
