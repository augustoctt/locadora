package com.locadoradiscos.entity;

import jakarta.persistence.*;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;

/** Entidade Base 2. */
@Entity
@Table(name = "clientes")
public class Cliente {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String nome;

    @Column(nullable = false, unique = true)
    private String email;

    @Column(name = "senha_hash")
    private String senhaHash;

    @Column(name = "data_cadastro", nullable = false, updatable = false)
    private LocalDate dataCadastro;

    /** null quando o cliente está liberado. */
    @Column(name = "bloqueado_ate")
    private LocalDate bloqueadoAte;

    @OneToMany(mappedBy = "cliente")
    private List<Locacao> locacoes = new ArrayList<>();

    @PrePersist
    void definirDataCadastro() {
        this.dataCadastro = LocalDate.now();
    }

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getNome() { return nome; }
    public void setNome(String nome) { this.nome = nome; }

    public String getEmail() { return email; }
    public void setEmail(String email) { this.email = email; }

    public String getSenhaHash() { return senhaHash; }
    public void setSenhaHash(String senhaHash) { this.senhaHash = senhaHash; }

    public LocalDate getDataCadastro() { return dataCadastro; }
    public void setDataCadastro(LocalDate dataCadastro) { this.dataCadastro = dataCadastro; }

    public LocalDate getBloqueadoAte() { return bloqueadoAte; }
    public void setBloqueadoAte(LocalDate bloqueadoAte) { this.bloqueadoAte = bloqueadoAte; }

    public List<Locacao> getLocacoes() { return locacoes; }
    public void setLocacoes(List<Locacao> locacoes) { this.locacoes = locacoes; }
}
