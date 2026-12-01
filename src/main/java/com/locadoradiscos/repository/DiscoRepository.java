package com.locadoradiscos.repository;

import com.locadoradiscos.entity.Disco;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface DiscoRepository extends JpaRepository<Disco, Long> {

    List<Disco> findByTituloContainingIgnoreCase(String titulo);

    boolean existsByCodigoCatalogo(String codigoCatalogo);

    boolean existsByCodigoCatalogoAndIdNot(String codigoCatalogo, Long id);
}
