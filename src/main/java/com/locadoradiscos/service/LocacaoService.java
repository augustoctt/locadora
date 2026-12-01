package com.locadoradiscos.service;

import com.locadoradiscos.dto.LocacaoRequest;
import com.locadoradiscos.dto.LocacaoResponse;
import com.locadoradiscos.entity.Cliente;
import com.locadoradiscos.entity.Disco;
import com.locadoradiscos.entity.Locacao;
import com.locadoradiscos.entity.StatusLocacao;
import com.locadoradiscos.exception.RecursoNaoEncontradoException;
import com.locadoradiscos.exception.RegraNegocioException;
import com.locadoradiscos.repository.ClienteRepository;
import com.locadoradiscos.repository.DiscoRepository;
import com.locadoradiscos.repository.LocacaoRepository;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.List;

/**
 * Concentra TODAS as regras de negócio da locadora:
 *  RN1 - Disponibilidade: um disco não pode ser locado se já estiver locado e não devolvido.
 *  RN2 - Limite: cada cliente pode ter no máximo 3 locações ativas.
 *  RN3 - Cálculo automático: devolução prevista (+5 dias) e valor da locação (diária x 5).
 *  RN4 - Penalidade: multa de 50% da diária por dia de atraso; atraso > 5 dias bloqueia o cliente por 30 dias.
 */
@Service
public class LocacaoService {

    static final int PRAZO_DIAS = 5;
    static final int LIMITE_LOCACOES_ATIVAS = 3;
    static final int ATRASO_TOLERADO_SEM_BLOQUEIO = 5;
    static final int DIAS_DE_BLOQUEIO = 30;
    static final BigDecimal MULTA_DIARIA_PERCENTUAL = new BigDecimal("0.50");
    private static final List<StatusLocacao> STATUS_ATIVOS =
            List.of(StatusLocacao.EM_ANDAMENTO, StatusLocacao.ATRASADO);

    private final LocacaoRepository locacaoRepository;
    private final DiscoRepository discoRepository;
    private final ClienteRepository clienteRepository;

    public LocacaoService(LocacaoRepository locacaoRepository,
                          DiscoRepository discoRepository,
                          ClienteRepository clienteRepository) {
        this.locacaoRepository = locacaoRepository;
        this.discoRepository = discoRepository;
        this.clienteRepository = clienteRepository;
    }

    @Transactional
    public LocacaoResponse registrar(LocacaoRequest request) {
        Cliente cliente = clienteRepository.findById(request.clienteId())
                .orElseThrow(() -> new RecursoNaoEncontradoException("Cliente", request.clienteId()));
        return registrar(request, cliente);
    }

    @Transactional
    public LocacaoResponse registrarParaCliente(LocacaoRequest request, String emailCliente) {
        Cliente cliente = clienteRepository.findByEmailIgnoreCase(emailCliente)
                .orElseThrow(() -> new RecursoNaoEncontradoException("Cliente", emailCliente));
        return registrar(request, cliente);
    }

    private LocacaoResponse registrar(LocacaoRequest request, Cliente cliente) {
        atualizarAtrasos();

        Disco disco = discoRepository.findById(request.discoId())
                .orElseThrow(() -> new RecursoNaoEncontradoException("Disco", request.discoId()));
        LocalDate hoje = LocalDate.now();

        // RN4 (bloqueio): cliente penalizado não pode realizar novas locações
        if (cliente.getBloqueadoAte() != null && cliente.getBloqueadoAte().isAfter(hoje)) {
            throw new RegraNegocioException("Cliente bloqueado para novas locações até " + cliente.getBloqueadoAte());
        }

        // RN1: disponibilidade do disco
        if (locacaoRepository.existsByDiscoIdAndStatusIn(disco.getId(), STATUS_ATIVOS)) {
            throw new RegraNegocioException("O disco '" + disco.getTitulo() + "' já está locado e ainda não foi devolvido");
        }

        // RN2: limite de locações ativas por cliente
        if (locacaoRepository.countByClienteIdAndStatusIn(cliente.getId(), STATUS_ATIVOS) >= LIMITE_LOCACOES_ATIVAS) {
            throw new RegraNegocioException("Cliente atingiu o limite de " + LIMITE_LOCACOES_ATIVAS + " locações ativas");
        }

        // RN3: datas e valores calculados no backend (nunca vêm do JSON)
        Locacao locacao = new Locacao();
        locacao.setDisco(disco);
        locacao.setCliente(cliente);
        locacao.setDataLocacao(hoje);
        locacao.setDataDevolucaoPrevista(hoje.plusDays(PRAZO_DIAS));
        locacao.setValorLocacao(disco.getValorDiaria().multiply(BigDecimal.valueOf(PRAZO_DIAS)));
        locacao.setValorMulta(BigDecimal.ZERO);
        locacao.setStatus(StatusLocacao.EM_ANDAMENTO);

        return LocacaoResponse.from(locacaoRepository.save(locacao));
    }

    @Transactional
    public LocacaoResponse devolver(Long id) {
        Locacao locacao = buscarEntidade(id);
        if (locacao.getStatus() == StatusLocacao.DEVOLVIDO) {
            throw new RegraNegocioException("Esta locação já foi devolvida em " + locacao.getDataDevolucaoEfetiva());
        }

        LocalDate hoje = LocalDate.now();
        locacao.setDataDevolucaoEfetiva(hoje);
        locacao.setStatus(StatusLocacao.DEVOLVIDO);

        // RN4: multa e bloqueio por atraso
        long diasAtraso = ChronoUnit.DAYS.between(locacao.getDataDevolucaoPrevista(), hoje);
        if (diasAtraso > 0) {
            BigDecimal multa = locacao.getDisco().getValorDiaria()
                    .multiply(MULTA_DIARIA_PERCENTUAL)
                    .multiply(BigDecimal.valueOf(diasAtraso))
                    .setScale(2, RoundingMode.HALF_UP);
            locacao.setValorMulta(multa);

            if (diasAtraso > ATRASO_TOLERADO_SEM_BLOQUEIO) {
                locacao.getCliente().setBloqueadoAte(hoje.plusDays(DIAS_DE_BLOQUEIO));
            }
        }
        return LocacaoResponse.from(locacaoRepository.save(locacao));
    }

    @Transactional
    public List<LocacaoResponse> listar() {
        atualizarAtrasos();
        return locacaoRepository.findAll().stream().map(LocacaoResponse::from).toList();
    }

    @Transactional
    public LocacaoResponse buscarPorId(Long id) {
        atualizarAtrasos();
        return LocacaoResponse.from(buscarEntidade(id));
    }

    @Transactional
    public LocacaoResponse buscarPorIdDoCliente(Long id, String emailCliente) {
        atualizarAtrasos();
        Locacao locacao = buscarEntidade(id);
        if (!locacao.getCliente().getEmail().equalsIgnoreCase(emailCliente)) {
            throw new AccessDeniedException("Você não tem acesso a esta locação");
        }
        return LocacaoResponse.from(locacao);
    }

    @Transactional
    public List<LocacaoResponse> listarPorDisco(Long discoId) {
        if (!discoRepository.existsById(discoId)) {
            throw new RecursoNaoEncontradoException("Disco", discoId);
        }
        atualizarAtrasos();
        return locacaoRepository.findByDiscoId(discoId).stream().map(LocacaoResponse::from).toList();
    }

    @Transactional
    public List<LocacaoResponse> listarPorCliente(Long clienteId) {
        if (!clienteRepository.existsById(clienteId)) {
            throw new RecursoNaoEncontradoException("Cliente", clienteId);
        }
        atualizarAtrasos();
        return locacaoRepository.findByClienteId(clienteId).stream().map(LocacaoResponse::from).toList();
    }

    @Transactional
    public List<LocacaoResponse> listarDoCliente(String emailCliente) {
        Cliente cliente = clienteRepository.findByEmailIgnoreCase(emailCliente)
                .orElseThrow(() -> new RecursoNaoEncontradoException("Cliente", emailCliente));
        atualizarAtrasos();
        return locacaoRepository.findByClienteId(cliente.getId()).stream()
                .map(LocacaoResponse::from).toList();
    }

    /** Locações em andamento com prazo vencido passam a ATRASADO. */
    private void atualizarAtrasos() {
        locacaoRepository
                .findByStatusAndDataDevolucaoPrevistaBefore(StatusLocacao.EM_ANDAMENTO, LocalDate.now())
                .forEach(l -> l.setStatus(StatusLocacao.ATRASADO));
    }

    private Locacao buscarEntidade(Long id) {
        return locacaoRepository.findById(id)
                .orElseThrow(() -> new RecursoNaoEncontradoException("Locação", id));
    }
}
