package com.locadoradiscos.service;

import com.locadoradiscos.dto.DiscoRequest;
import com.locadoradiscos.dto.DiscoResponse;
import com.locadoradiscos.entity.Disco;
import com.locadoradiscos.exception.RecursoNaoEncontradoException;
import com.locadoradiscos.exception.RegraNegocioException;
import com.locadoradiscos.repository.DiscoRepository;
import com.locadoradiscos.repository.LocacaoRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Comparator;
import java.util.List;

@Service
public class DiscoService {

    private final DiscoRepository discoRepository;
    private final LocacaoRepository locacaoRepository;

    public DiscoService(DiscoRepository discoRepository, LocacaoRepository locacaoRepository) {
        this.discoRepository = discoRepository;
        this.locacaoRepository = locacaoRepository;
    }

    @Transactional
    public DiscoResponse criar(DiscoRequest request) {
        Disco disco = new Disco();
        preencher(disco, request);
        disco.setCodigoCatalogo(proximoCodigo());
        return DiscoResponse.from(discoRepository.save(disco));
    }

    @Transactional(readOnly = true)
    public List<DiscoResponse> listar() {
        return discoRepository.findAll().stream().map(DiscoResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public DiscoResponse buscarPorId(Long id) {
        return DiscoResponse.from(buscarEntidade(id));
    }

    @Transactional(readOnly = true)
    public List<DiscoResponse> buscarPorTitulo(String titulo) {
        return discoRepository.findByTituloContainingIgnoreCase(titulo).stream()
                .map(DiscoResponse::from).toList();
    }

    @Transactional
    public DiscoResponse atualizar(Long id, DiscoRequest request) {
        Disco disco = buscarEntidade(id);
        if (request.codigoCatalogo() != null
                && !request.codigoCatalogo().isBlank()
                && discoRepository.existsByCodigoCatalogoAndIdNot(request.codigoCatalogo(), id)) {
            throw new RegraNegocioException("Já existe outro disco com o código de catálogo " + request.codigoCatalogo());
        }
        preencher(disco, request);
        return DiscoResponse.from(discoRepository.save(disco));
    }

    @Transactional
    public void excluir(Long id) {
        Disco disco = buscarEntidade(id);
        if (locacaoRepository.existsByDiscoId(id)) {
            throw new RegraNegocioException("Disco não pode ser excluído: possui locações vinculadas");
        }
        discoRepository.delete(disco);
    }

    private Disco buscarEntidade(Long id) {
        return discoRepository.findById(id)
                .orElseThrow(() -> new RecursoNaoEncontradoException("Disco", id));
    }

    private void preencher(Disco disco, DiscoRequest r) {
        disco.setTitulo(r.titulo());
        disco.setArtista(r.artista());
        disco.setGenero(r.genero());
        disco.setAnoLancamento(r.anoLancamento());
        if (r.codigoCatalogo() != null && !r.codigoCatalogo().isBlank()) {
            disco.setCodigoCatalogo(r.codigoCatalogo());
        }
        disco.setValorDiaria(r.valorDiaria());
    }

    private String proximoCodigo() {
        int maiorNumero = discoRepository.findAll().stream()
                .map(Disco::getCodigoCatalogo)
                .filter(codigo -> codigo != null && codigo.matches("LD-\\d+"))
                .map(codigo -> Integer.parseInt(codigo.substring(3)))
                .max(Comparator.naturalOrder())
                .orElse(0);
        return String.format("LD-%03d", maiorNumero + 1);
    }
}
