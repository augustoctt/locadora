package com.locadoradiscos.dto;

import jakarta.validation.constraints.NotNull;

public record LocacaoRequest(
        @NotNull(message = "O id do disco é obrigatório") Long discoId,
        @NotNull(message = "O id do cliente é obrigatório") Long clienteId
) {}
