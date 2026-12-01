package com.locadoradiscos.dto;

import com.locadoradiscos.entity.Cliente;
import java.time.LocalDate;

public record ClienteResponse(
        Long id,
        String nome,
        String email,
        LocalDate dataCadastro,
        LocalDate bloqueadoAte,
        boolean temAcesso
) {
    public static ClienteResponse from(Cliente c) {
        return new ClienteResponse(c.getId(), c.getNome(), c.getEmail(),
                c.getDataCadastro(), c.getBloqueadoAte(), c.getSenhaHash() != null);
    }
}
