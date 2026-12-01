package com.locadoradiscos.dto;

import com.locadoradiscos.entity.Locacao;
import com.locadoradiscos.entity.StatusLocacao;
import java.math.BigDecimal;
import java.time.LocalDate;

public record LocacaoResponse(
        Long id,
        Long discoId,
        String discoTitulo,
        Long clienteId,
        String clienteNome,
        LocalDate dataLocacao,
        LocalDate dataDevolucaoPrevista,
        LocalDate dataDevolucaoEfetiva,
        BigDecimal valorLocacao,
        BigDecimal valorMulta,
        BigDecimal valorTotal,
        StatusLocacao status
) {
    public static LocacaoResponse from(Locacao l) {
        return new LocacaoResponse(
                l.getId(),
                l.getDisco().getId(), l.getDisco().getTitulo(),
                l.getCliente().getId(), l.getCliente().getNome(),
                l.getDataLocacao(), l.getDataDevolucaoPrevista(), l.getDataDevolucaoEfetiva(),
                l.getValorLocacao(), l.getValorMulta(),
                l.getValorLocacao().add(l.getValorMulta()),
                l.getStatus());
    }
}
