package com.locadoradiscos.controller;

import com.locadoradiscos.dto.LocacaoRequest;
import com.locadoradiscos.dto.LocacaoResponse;
import com.locadoradiscos.service.LocacaoService;
import jakarta.validation.Valid;
import org.springframework.security.core.Authentication;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.authority.AuthorityUtils;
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
    public ResponseEntity<LocacaoResponse> registrar(@Valid @RequestBody LocacaoRequest request,
                                                      Authentication authentication) {
        LocacaoResponse criada = isAdmin(authentication)
                ? locacaoService.registrar(request)
                : locacaoService.registrarParaCliente(request, authentication.getName());
        return ResponseEntity.created(URI.create("/locacoes/" + criada.id())).body(criada);
    }

    @GetMapping
    public ResponseEntity<List<LocacaoResponse>> listar(Authentication authentication) {
        List<LocacaoResponse> locacoes = isAdmin(authentication)
                ? locacaoService.listar()
                : locacaoService.listarDoCliente(authentication.getName());
        return ResponseEntity.ok(locacoes);
    }

    @GetMapping("/{id}")
    public ResponseEntity<LocacaoResponse> buscarPorId(@PathVariable Long id, Authentication authentication) {
        LocacaoResponse locacao = isAdmin(authentication)
                ? locacaoService.buscarPorId(id)
                : locacaoService.buscarPorIdDoCliente(id, authentication.getName());
        return ResponseEntity.ok(locacao);
    }

    @PatchMapping("/{id}/devolucao")
    public ResponseEntity<LocacaoResponse> devolver(@PathVariable Long id) {
        return ResponseEntity.ok(locacaoService.devolver(id));
    }

    private boolean isAdmin(Authentication authentication) {
        return AuthorityUtils.authorityListToSet(authentication.getAuthorities()).contains("ROLE_ADMIN");
    }
}
