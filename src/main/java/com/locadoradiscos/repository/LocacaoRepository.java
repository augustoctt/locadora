package com.locadoradiscos.repository;

import com.locadoradiscos.entity.Locacao;
import com.locadoradiscos.entity.StatusLocacao;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.Collection;
import java.util.List;
import java.util.Set;

public interface LocacaoRepository extends JpaRepository<Locacao, Long> {

    List<Locacao> findByDiscoId(Long discoId);

    List<Locacao> findByClienteId(Long clienteId);

    boolean existsByDiscoId(Long discoId);

    boolean existsByClienteId(Long clienteId);

    boolean existsByDiscoIdAndStatusIn(Long discoId, Collection<StatusLocacao> status);

    @Query("select distinct l.disco.id from Locacao l where l.status in :status")
    Set<Long> findDiscoIdsWithStatusIn(@Param("status") Collection<StatusLocacao> status);

    long countByClienteIdAndStatusIn(Long clienteId, Collection<StatusLocacao> status);

    List<Locacao> findByStatusAndDataDevolucaoPrevistaBefore(StatusLocacao status, LocalDate data);
}
