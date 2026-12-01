package com.locadoradiscos.controller;

import com.locadoradiscos.dto.DiscoRequest;
import com.locadoradiscos.dto.DiscoResponse;
import com.locadoradiscos.dto.LocacaoResponse;
import com.locadoradiscos.service.DiscoService;
import com.locadoradiscos.service.LocacaoService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.net.URI;
import java.util.List;

@RestController
@RequestMapping("/discos")
public class DiscoController {

    private final DiscoService discoService;
    private final LocacaoService locacaoService;

    public DiscoController(DiscoService discoService, LocacaoService locacaoService) {
        this.discoService = discoService;
        this.locacaoService = locacaoService;
    }

    @PostMapping
    public ResponseEntity<DiscoResponse> criar(@Valid @RequestBody DiscoRequest request) {
        DiscoResponse criado = discoService.criar(request);
        return ResponseEntity.created(URI.create("/discos/" + criado.id())).body(criado);
    }

    @GetMapping
    public ResponseEntity<List<DiscoResponse>> listar() {
        return ResponseEntity.ok(discoService.listar());
    }

    @GetMapping("/busca")
    public ResponseEntity<List<DiscoResponse>> buscarPorTitulo(@RequestParam String titulo) {
        return ResponseEntity.ok(discoService.buscarPorTitulo(titulo));
    }

    @GetMapping("/{id}")
    public ResponseEntity<DiscoResponse> buscarPorId(@PathVariable Long id) {
        return ResponseEntity.ok(discoService.buscarPorId(id));
    }

    @PutMapping("/{id}")
    public ResponseEntity<DiscoResponse> atualizar(@PathVariable Long id, @Valid @RequestBody DiscoRequest request) {
        return ResponseEntity.ok(discoService.atualizar(id, request));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> excluir(@PathVariable Long id) {
        discoService.excluir(id);
        return ResponseEntity.noContent().build();
    }

    @GetMapping("/{id}/locacoes")
    public ResponseEntity<List<LocacaoResponse>> listarLocacoes(@PathVariable Long id) {
        return ResponseEntity.ok(locacaoService.listarPorDisco(id));
    }
}
