package com.locadoradiscos.controller;

import com.locadoradiscos.dto.LoginRequest;
import com.locadoradiscos.dto.UsuarioResponse;
import com.locadoradiscos.exception.RecursoNaoEncontradoException;
import com.locadoradiscos.repository.ClienteRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.validation.Valid;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.authority.AuthorityUtils;
import org.springframework.security.core.context.SecurityContext;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.authentication.session.SessionAuthenticationStrategy;
import org.springframework.security.web.context.SecurityContextRepository;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/auth")
public class AuthController {

    private final AuthenticationManager authenticationManager;
    private final SessionAuthenticationStrategy sessionAuthenticationStrategy;
    private final SecurityContextRepository securityContextRepository;
    private final ClienteRepository clienteRepository;

    public AuthController(AuthenticationManager authenticationManager,
                          SessionAuthenticationStrategy sessionAuthenticationStrategy,
                          SecurityContextRepository securityContextRepository,
                          ClienteRepository clienteRepository) {
        this.authenticationManager = authenticationManager;
        this.sessionAuthenticationStrategy = sessionAuthenticationStrategy;
        this.securityContextRepository = securityContextRepository;
        this.clienteRepository = clienteRepository;
    }

    @GetMapping("/csrf")
    public CsrfToken csrf(CsrfToken csrfToken) {
        return csrfToken;
    }

    @PostMapping("/login")
    public UsuarioResponse login(@Valid @RequestBody LoginRequest request,
                                 HttpServletRequest servletRequest,
                                 HttpServletResponse servletResponse) {
        Authentication authentication = authenticationManager.authenticate(
                UsernamePasswordAuthenticationToken.unauthenticated(request.usuario(), request.senha()));
        sessionAuthenticationStrategy.onAuthentication(authentication, servletRequest, servletResponse);

        SecurityContext context = SecurityContextHolder.createEmptyContext();
        context.setAuthentication(authentication);
        SecurityContextHolder.setContext(context);
        securityContextRepository.saveContext(context, servletRequest, servletResponse);
        return perfil(authentication);
    }

    @GetMapping("/me")
    public UsuarioResponse usuarioAtual(Authentication authentication) {
        return perfil(authentication);
    }

    private UsuarioResponse perfil(Authentication authentication) {
        boolean administrador = AuthorityUtils.authorityListToSet(authentication.getAuthorities())
                .contains("ROLE_ADMIN");
        if (administrador) {
            return new UsuarioResponse(null, authentication.getName(), "Administrador", "ADMIN");
        }

        var cliente = clienteRepository.findByEmailIgnoreCase(authentication.getName())
                .orElseThrow(() -> new RecursoNaoEncontradoException("Cliente", authentication.getName()));
        return new UsuarioResponse(cliente.getId(), cliente.getEmail(), cliente.getNome(), "CLIENTE");
    }
}
