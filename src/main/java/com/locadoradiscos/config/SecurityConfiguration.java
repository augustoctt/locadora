package com.locadoradiscos.config;

import com.locadoradiscos.repository.ClienteRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.config.annotation.authentication.configuration.AuthenticationConfiguration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;
import org.springframework.security.web.authentication.session.ChangeSessionIdAuthenticationStrategy;
import org.springframework.security.web.authentication.session.SessionAuthenticationStrategy;
import org.springframework.security.web.csrf.CookieCsrfTokenRepository;
import org.springframework.security.web.csrf.CsrfTokenRepository;
import org.springframework.security.web.csrf.CsrfTokenRequestAttributeHandler;
import org.springframework.security.web.context.HttpSessionSecurityContextRepository;
import org.springframework.security.web.context.SecurityContextRepository;

@Configuration
public class SecurityConfiguration {

    @Bean
    PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    UserDetailsService userDetailsService(
            ClienteRepository clienteRepository,
            PasswordEncoder passwordEncoder,
            @Value("${app.security.admin.username:admin}") String adminUsername,
            @Value("${app.security.admin.password:}") String adminPassword) {
        UserDetails administrator = null;
        if (!adminPassword.isBlank()) {
            if (adminUsername.isBlank() || adminPassword.length() < 12) {
                throw new IllegalStateException(
                        "A conta administrativa exige usuário e senha com pelo menos 12 caracteres");
            }
            administrator = User.withUsername(adminUsername)
                    .password(passwordEncoder.encode(adminPassword))
                    .roles("ADMIN")
                    .build();
        }
        UserDetails adminAccount = administrator;

        return username -> {
            if (adminAccount != null && adminAccount.getUsername().equalsIgnoreCase(username)) {
                return adminAccount;
            }
            return clienteRepository.findByEmailIgnoreCase(username)
                    .filter(cliente -> cliente.getSenhaHash() != null)
                    .map(cliente -> User.withUsername(cliente.getEmail())
                            .password(cliente.getSenhaHash())
                            .roles("CLIENTE")
                            .build())
                    .orElseThrow(() -> new UsernameNotFoundException("Usuário ou senha inválidos"));
        };
    }

    @Bean
    AuthenticationManager authenticationManager(AuthenticationConfiguration configuration) throws Exception {
        return configuration.getAuthenticationManager();
    }

    @Bean
    SecurityContextRepository securityContextRepository() {
        return new HttpSessionSecurityContextRepository();
    }

    @Bean
    CsrfTokenRepository csrfTokenRepository() {
        CookieCsrfTokenRepository repository = CookieCsrfTokenRepository.withHttpOnlyFalse();
        repository.setCookiePath("/");
        return repository;
    }

    @Bean
    SecurityFilterChain securityFilterChain(HttpSecurity http,
                                             CsrfTokenRepository csrfTokenRepository,
                                             SecurityContextRepository securityContextRepository) throws Exception {
        http
                .securityContext(context -> context.securityContextRepository(securityContextRepository))
                .csrf(csrf -> csrf
                        .csrfTokenRepository(csrfTokenRepository)
                        .csrfTokenRequestHandler(new CsrfTokenRequestAttributeHandler())
                        .ignoringRequestMatchers("/h2-console/**"))
                .headers(headers -> headers.frameOptions(frame -> frame.sameOrigin()))
                .exceptionHandling(exceptions -> exceptions
                        .authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED)))
                .authorizeHttpRequests(authorize -> authorize
                        .requestMatchers("/", "/index.html", "/default-cover.svg", "/covers/**", "/error",
                                "/auth/csrf", "/auth/login").permitAll()
                        .requestMatchers("/h2-console/**").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.GET, "/discos/*/locacoes").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.GET, "/discos", "/discos/**").permitAll()
                        .requestMatchers("/discos/**", "/clientes/**").hasRole("ADMIN")
                        .requestMatchers("/auth/me", "/locacoes", "/locacoes/*").authenticated()
                        .requestMatchers(HttpMethod.POST, "/locacoes").authenticated()
                        .requestMatchers("/locacoes/**").hasRole("ADMIN")
                        .anyRequest().authenticated())
                .formLogin(AbstractHttpConfigurer::disable)
                .httpBasic(AbstractHttpConfigurer::disable)
                .logout(logout -> logout
                        .logoutUrl("/auth/logout")
                        .logoutSuccessHandler((request, response, authentication) -> response.setStatus(204)));
        return http.build();
    }

    @Bean
    SessionAuthenticationStrategy sessionAuthenticationStrategy(
            CsrfTokenRepository csrfTokenRepository) {
        return new org.springframework.security.web.authentication.session.CompositeSessionAuthenticationStrategy(
                java.util.List.of(
                        new ChangeSessionIdAuthenticationStrategy(),
                        new org.springframework.security.web.csrf.CsrfAuthenticationStrategy(csrfTokenRepository)));
    }
}
