package com.locadoradiscos;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.locadoradiscos.entity.Cliente;
import com.locadoradiscos.entity.Disco;
import com.locadoradiscos.entity.Locacao;
import com.locadoradiscos.entity.StatusLocacao;
import com.locadoradiscos.repository.ClienteRepository;
import com.locadoradiscos.repository.DiscoRepository;
import com.locadoradiscos.repository.LocacaoRepository;
import jakarta.servlet.http.Cookie;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import java.math.BigDecimal;
import java.time.LocalDate;

import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest(properties = {
        "app.seed.enabled=false",
        "spring.jpa.show-sql=false",
        "app.security.admin.username=admin",
        "app.security.admin.password=test-admin-password-123"
})
@AutoConfigureMockMvc
class SecurityAndRentalIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private ClienteRepository clienteRepository;

    @Autowired
    private DiscoRepository discoRepository;

    @Autowired
    private LocacaoRepository locacaoRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    private Cliente cliente;
    private Cliente outroCliente;
    private Disco disco;
    private Disco outroDisco;
    private Locacao locacaoDoOutroCliente;

    @BeforeEach
    void prepararDados() {
        locacaoRepository.deleteAll();
        discoRepository.deleteAll();
        clienteRepository.deleteAll();

        cliente = salvarCliente("Ana", "ana@example.com", "cliente-password-123");
        outroCliente = salvarCliente("Bruno", "bruno@example.com", "outro-password-123");
        disco = salvarDisco("Disco A", "LD-001");
        outroDisco = salvarDisco("Disco B", "LD-002");
        locacaoDoOutroCliente = salvarLocacao(outroDisco, outroCliente);
    }

    @Test
    void catalogoPublicoMasOperacoesDeGestaoExigemAutenticacao() throws Exception {
        mockMvc.perform(get("/discos"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].disponivel").value(true))
                .andExpect(jsonPath("$[1].disponivel").value(false));

        mockMvc.perform(get("/clientes"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void administradorCriaContaComSenhaHashEClienteNaoAcessaGestao() throws Exception {
        login("admin", "test-admin-password-123");
        TokenCsrf csrf = obterCsrf();

        mockMvc.perform(post("/clientes")
                        .with(user("admin").roles("ADMIN"))
                        .cookie(csrf.cookie())
                        .header("X-XSRF-TOKEN", csrf.token())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"nome":"Carla","email":"CARLA@example.com","senha":"senha-segura-123"}
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.email").value("carla@example.com"))
                .andExpect(jsonPath("$.temAcesso").value(true));

        Cliente conta = clienteRepository.findByEmailIgnoreCase("carla@example.com").orElseThrow();
        assertNotNull(conta.getSenhaHash());
        assertTrue(passwordEncoder.matches("senha-segura-123", conta.getSenhaHash()));

        login("carla@example.com", "senha-segura-123");
        mockMvc.perform(get("/clientes").with(user("carla@example.com").roles("CLIENTE")))
                .andExpect(status().isForbidden());
    }

    @Test
    void clienteSoVeSeuHistoricoEIdentidadeNaoPodeSerForjadaNaLocacao() throws Exception {
        login("ana@example.com", "cliente-password-123");

        mockMvc.perform(get("/locacoes").with(user("ana@example.com").roles("CLIENTE")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));

        TokenCsrf csrf = obterCsrf();
        mockMvc.perform(post("/locacoes")
                        .with(user("ana@example.com").roles("CLIENTE"))
                        .cookie(csrf.cookie())
                        .header("X-XSRF-TOKEN", csrf.token())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(java.util.Map.of(
                                "discoId", disco.getId(), "clienteId", outroCliente.getId()))))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.clienteId").value(cliente.getId()));

        mockMvc.perform(get("/locacoes").with(user("ana@example.com").roles("CLIENTE")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].clienteId").value(cliente.getId()));

        mockMvc.perform(get("/locacoes/{id}", locacaoDoOutroCliente.getId())
                        .with(user("ana@example.com").roles("CLIENTE")))
                .andExpect(status().isForbidden());
    }

    private void login(String usuario, String senha) throws Exception {
        TokenCsrf csrf = obterCsrf();
        mockMvc.perform(post("/auth/login")
                        .cookie(csrf.cookie())
                        .header("X-XSRF-TOKEN", csrf.token())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(java.util.Map.of(
                                "usuario", usuario, "senha", senha))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.perfil").value(usuario.equals("admin") ? "ADMIN" : "CLIENTE"));
    }

    private TokenCsrf obterCsrf() throws Exception {
        MvcResult result = mockMvc.perform(get("/auth/csrf"))
                .andExpect(status().isOk())
                .andReturn();
        JsonNode body = objectMapper.readTree(result.getResponse().getContentAsString());
        return new TokenCsrf(result.getResponse().getCookie("XSRF-TOKEN"), body.path("token").asText());
    }

    private Cliente salvarCliente(String nome, String email, String senha) {
        Cliente value = new Cliente();
        value.setNome(nome);
        value.setEmail(email);
        value.setSenhaHash(passwordEncoder.encode(senha));
        return clienteRepository.save(value);
    }

    private Disco salvarDisco(String titulo, String codigo) {
        Disco value = new Disco();
        value.setTitulo(titulo);
        value.setArtista("Artista");
        value.setGenero("MPB");
        value.setAnoLancamento(2000);
        value.setCodigoCatalogo(codigo);
        value.setValorDiaria(new BigDecimal("8.00"));
        return discoRepository.save(value);
    }

    private Locacao salvarLocacao(Disco disco, Cliente cliente) {
        Locacao value = new Locacao();
        value.setDisco(disco);
        value.setCliente(cliente);
        value.setDataLocacao(LocalDate.now());
        value.setDataDevolucaoPrevista(LocalDate.now().plusDays(5));
        value.setValorLocacao(new BigDecimal("40.00"));
        value.setValorMulta(BigDecimal.ZERO);
        value.setStatus(StatusLocacao.EM_ANDAMENTO);
        return locacaoRepository.save(value);
    }

    private record TokenCsrf(Cookie cookie, String token) {}
}
