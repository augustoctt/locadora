package com.locadoradiscos.controller;

import com.locadoradiscos.dto.LocacaoRequest;
import com.locadoradiscos.dto.LocacaoResponse;
import com.locadoradiscos.service.LocacaoService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.net.URI;
import java.util.List;

@RestController
@RequestMapping("/locacoes")
public class LocacaoController {

    private final LocacaoService locacaoService;

    public LocacaoController(LocacaoService locacaoService) {
        this.locacaoService = locacaoService;
    }

    @PostMapping
    public ResponseEntity<LocacaoResponse> registrar(@Valid @RequestBody LocacaoRequest request) {
        LocacaoResponse criada = locacaoService.registrar(request);
        return ResponseEntity.created(URI.create("/locacoes/" + criada.id())).body(criada);
    }

    @GetMapping
    public ResponseEntity<List<LocacaoResponse>> listar() {
        return ResponseEntity.ok(locacaoService.listar());
    }

    @GetMapping("/{id}")
    public ResponseEntity<LocacaoResponse> buscarPorId(@PathVariable Long id) {
        return ResponseEntity.ok(locacaoService.buscarPorId(id));
    }

    @PatchMapping("/{id}/devolucao")
    public ResponseEntity<LocacaoResponse> devolver(@PathVariable Long id) {
        return ResponseEntity.ok(locacaoService.devolver(id));
    }
}
