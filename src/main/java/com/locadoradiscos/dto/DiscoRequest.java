package com.locadoradiscos.dto;

import jakarta.validation.constraints.*;
import java.math.BigDecimal;

public record DiscoRequest(
        @NotBlank(message = "O título é obrigatório") String titulo,
        @NotBlank(message = "O artista é obrigatório") String artista,
        @NotBlank(message = "O gênero é obrigatório") String genero,
        @NotNull(message = "O ano de lançamento é obrigatório")
        @Min(value = 1900, message = "O ano de lançamento deve ser a partir de 1900")
        @Max(value = 2100, message = "O ano de lançamento deve ser até 2100") Integer anoLancamento,
        String codigoCatalogo,
        @NotNull(message = "O valor da diária é obrigatório")
        @DecimalMin(value = "0.01", message = "O valor da diária deve ser maior que zero") BigDecimal valorDiaria
) {}
