package com.locadoradiscos.service;

import com.locadoradiscos.dto.DiscoRequest;
import com.locadoradiscos.dto.DiscoResponse;
import com.locadoradiscos.entity.Disco;
import com.locadoradiscos.entity.StatusLocacao;
import com.locadoradiscos.exception.RecursoNaoEncontradoException;
import com.locadoradiscos.exception.RegraNegocioException;
import com.locadoradiscos.repository.DiscoRepository;
import com.locadoradiscos.repository.LocacaoRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Comparator;
import java.util.List;
import java.util.Set;

@Service
public class DiscoService {

    private static final List<StatusLocacao> STATUS_ATIVOS =
            List.of(StatusLocacao.EM_ANDAMENTO, StatusLocacao.ATRASADO);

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
        return DiscoResponse.from(discoRepository.save(disco), true);
    }

    @Transactional(readOnly = true)
    public List<DiscoResponse> listar() {
        return respostas(discoRepository.findAll());
    }

    @Transactional(readOnly = true)
    public DiscoResponse buscarPorId(Long id) {
        Disco disco = buscarEntidade(id);
        boolean disponivel = !locacaoRepository.existsByDiscoIdAndStatusIn(disco.getId(), STATUS_ATIVOS);
        return DiscoResponse.from(disco, disponivel);
    }

    @Transactional(readOnly = true)
    public List<DiscoResponse> buscarPorTitulo(String titulo) {
        return respostas(discoRepository.findByTituloContainingIgnoreCase(titulo));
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
        disco = discoRepository.save(disco);
        boolean disponivel = !locacaoRepository.existsByDiscoIdAndStatusIn(disco.getId(), STATUS_ATIVOS);
        return DiscoResponse.from(disco, disponivel);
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

    private List<DiscoResponse> respostas(List<Disco> discos) {
        Set<Long> locados = locacaoRepository.findDiscoIdsWithStatusIn(STATUS_ATIVOS);
        return discos.stream()
                .map(disco -> DiscoResponse.from(disco, !locados.contains(disco.getId())))
                .toList();
    }

}
