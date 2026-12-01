package com.locadoradiscos.service;

import com.locadoradiscos.dto.ClienteRequest;
import com.locadoradiscos.dto.ClienteResponse;
import com.locadoradiscos.entity.Cliente;
import com.locadoradiscos.exception.RecursoNaoEncontradoException;
import com.locadoradiscos.exception.RegraNegocioException;
import com.locadoradiscos.repository.ClienteRepository;
import com.locadoradiscos.repository.LocacaoRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class ClienteService {

    private final ClienteRepository clienteRepository;
    private final LocacaoRepository locacaoRepository;

    public ClienteService(ClienteRepository clienteRepository, LocacaoRepository locacaoRepository) {
        this.clienteRepository = clienteRepository;
        this.locacaoRepository = locacaoRepository;
    }

    @Transactional
    public ClienteResponse criar(ClienteRequest request) {
        if (clienteRepository.existsByEmail(request.email())) {
            throw new RegraNegocioException("Já existe um cliente com o e-mail " + request.email());
        }
        Cliente cliente = new Cliente();
        cliente.setNome(request.nome());
        cliente.setEmail(request.email());
        return ClienteResponse.from(clienteRepository.save(cliente)); // dataCadastro gerada via @PrePersist
    }

    @Transactional(readOnly = true)
    public List<ClienteResponse> listar() {
        return clienteRepository.findAll().stream().map(ClienteResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public ClienteResponse buscarPorId(Long id) {
        return ClienteResponse.from(buscarEntidade(id));
    }

    @Transactional
    public ClienteResponse atualizar(Long id, ClienteRequest request) {
        Cliente cliente = buscarEntidade(id);
        if (clienteRepository.existsByEmailAndIdNot(request.email(), id)) {
            throw new RegraNegocioException("Já existe outro cliente com o e-mail " + request.email());
        }
        cliente.setNome(request.nome());
        cliente.setEmail(request.email());
        return ClienteResponse.from(clienteRepository.save(cliente));
    }

    @Transactional
    public void excluir(Long id) {
        Cliente cliente = buscarEntidade(id);
        if (locacaoRepository.existsByClienteId(id)) {
            throw new RegraNegocioException("Cliente não pode ser excluído: possui histórico de locações");
        }
        clienteRepository.delete(cliente);
    }

    private Cliente buscarEntidade(Long id) {
        return clienteRepository.findById(id)
                .orElseThrow(() -> new RecursoNaoEncontradoException("Cliente", id));
    }
}
