package com.locadoradiscos.controller;

import com.locadoradiscos.dto.ClienteRequest;
import com.locadoradiscos.dto.ClienteResponse;
import com.locadoradiscos.dto.LocacaoResponse;
import com.locadoradiscos.service.ClienteService;
import com.locadoradiscos.service.LocacaoService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.net.URI;
import java.util.List;

@RestController
@RequestMapping("/clientes")
public class ClienteController {

    private final ClienteService clienteService;
    private final LocacaoService locacaoService;

    public ClienteController(ClienteService clienteService, LocacaoService locacaoService) {
        this.clienteService = clienteService;
        this.locacaoService = locacaoService;
    }

    @PostMapping
    public ResponseEntity<ClienteResponse> criar(@Valid @RequestBody ClienteRequest request) {
        ClienteResponse criado = clienteService.criar(request);
        return ResponseEntity.created(URI.create("/clientes/" + criado.id())).body(criado);
    }

    @GetMapping
    public ResponseEntity<List<ClienteResponse>> listar() {
        return ResponseEntity.ok(clienteService.listar());
    }

    @GetMapping("/{id}")
    public ResponseEntity<ClienteResponse> buscarPorId(@PathVariable Long id) {
        return ResponseEntity.ok(clienteService.buscarPorId(id));
    }

    @PutMapping("/{id}")
    public ResponseEntity<ClienteResponse> atualizar(@PathVariable Long id, @Valid @RequestBody ClienteRequest request) {
        return ResponseEntity.ok(clienteService.atualizar(id, request));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> excluir(@PathVariable Long id) {
        clienteService.excluir(id);
        return ResponseEntity.noContent().build();
    }

    @GetMapping("/{id}/locacoes")
    public ResponseEntity<List<LocacaoResponse>> listarLocacoes(@PathVariable Long id) {
        return ResponseEntity.ok(locacaoService.listarPorCliente(id));
    }
}
