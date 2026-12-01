package com.locadoradiscos.service;

import com.locadoradiscos.dto.ClienteRequest;
import com.locadoradiscos.dto.ClienteResponse;
import com.locadoradiscos.entity.Cliente;
import com.locadoradiscos.exception.RecursoNaoEncontradoException;
import com.locadoradiscos.exception.RegraNegocioException;
import com.locadoradiscos.repository.ClienteRepository;
import com.locadoradiscos.repository.LocacaoRepository;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Locale;

@Service
public class ClienteService {

    private final ClienteRepository clienteRepository;
    private final LocacaoRepository locacaoRepository;
    private final PasswordEncoder passwordEncoder;

    public ClienteService(ClienteRepository clienteRepository, LocacaoRepository locacaoRepository,
                          PasswordEncoder passwordEncoder) {
        this.clienteRepository = clienteRepository;
        this.locacaoRepository = locacaoRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Transactional
    public ClienteResponse criar(ClienteRequest request) {
        String email = normalizarEmail(request.email());
        if (clienteRepository.existsByEmail(email)) {
            throw new RegraNegocioException("Já existe um cliente com o e-mail " + email);
        }
        Cliente cliente = new Cliente();
        cliente.setNome(request.nome());
        cliente.setEmail(email);
        atualizarSenha(cliente, request.senha());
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
        String email = normalizarEmail(request.email());
        if (clienteRepository.existsByEmailAndIdNot(email, id)) {
            throw new RegraNegocioException("Já existe outro cliente com o e-mail " + email);
        }
        cliente.setNome(request.nome());
        cliente.setEmail(email);
        atualizarSenha(cliente, request.senha());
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

    private void atualizarSenha(Cliente cliente, String senha) {
        if (senha != null && !senha.isBlank()) {
            cliente.setSenhaHash(passwordEncoder.encode(senha));
        }
    }

    private String normalizarEmail(String email) {
        return email.trim().toLowerCase(Locale.ROOT);
    }
}
