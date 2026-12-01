package com.locadoradiscos.dto;

import com.locadoradiscos.entity.Disco;
import java.math.BigDecimal;

public record DiscoResponse(
        Long id,
        String titulo,
        String artista,
        String genero,
        Integer anoLancamento,
        String codigoCatalogo,
        BigDecimal valorDiaria,
        String capaUrl,
        boolean disponivel
) {
    public static DiscoResponse from(Disco d, boolean disponivel) {
        return new DiscoResponse(d.getId(), d.getTitulo(), d.getArtista(), d.getGenero(),
                d.getAnoLancamento(), d.getCodigoCatalogo(), d.getValorDiaria(), d.getCapaUrl(),
                disponivel);
    }
}
