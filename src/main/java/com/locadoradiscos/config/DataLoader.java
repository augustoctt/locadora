package com.locadoradiscos.config;

import com.locadoradiscos.entity.Cliente;
import com.locadoradiscos.entity.Disco;
import com.locadoradiscos.entity.Locacao;
import com.locadoradiscos.entity.StatusLocacao;
import com.locadoradiscos.repository.ClienteRepository;
import com.locadoradiscos.repository.DiscoRepository;
import com.locadoradiscos.repository.LocacaoRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.time.LocalDate;

/**
 * Popula o H2 para facilitar a demonstração (app.seed.enabled=true).
 * A locação 1 nasce 12 dias atrasada de propósito, para demonstrar a multa e o bloqueio (RN4).
 */
@Component
@ConditionalOnProperty(name = "app.seed.enabled", havingValue = "true")
public class DataLoader implements CommandLineRunner {

    private static final String[] ALBUNS = {
            "Clube da Esquina|Milton Nascimento|MPB|1972", "Construção|Chico Buarque|MPB|1971",
            "Acabou Chorare|Novos Baianos|MPB|1972", "Tropicália ou Panis et Circencis|Vários artistas|MPB|1968",
            "Chega de Saudade|João Gilberto|MPB|1959", "Elis & Tom|Elis Regina|MPB|1974",
            "Transa|Caetano Veloso|MPB|1972", "Expresso 2222|Gilberto Gil|MPB|1972",
            "Água Viva|Gal Costa|MPB|1978", "Alucinação|Belchior|MPB|1976",
            "A Tábua de Esmeralda|Jorge Ben Jor|MPB|1974", "Fruto Proibido|Rita Lee|MPB|1975",
            "Sinal Fechado|Chico Buarque|MPB|1974", "Minas|Milton Nascimento|MPB|1975",
            "Geraes|Milton Nascimento|MPB|1976", "Coração Bobo|Alceu Valença|MPB|1980",
            "Oásis de Bethânia|Maria Bethânia|MPB|1982", "Drama|Maria Bethânia|MPB|1972",
            "Rosa|Rosinha de Valença|MPB|1971", "Samba Esquema Novo|Jorge Ben Jor|MPB|1963",
            "Tim Maia|Tim Maia|MPB|1970", "Racional Vol. 1|Tim Maia|MPB|1975",
            "Nervos de Aço|Paulinho da Viola|MPB|1973", "Acabou Chorare|Novos Baianos|MPB|1972",
            "Clareana|Joyce|MPB|1975", "Clara Crocodilo|Arrigo Barnabé|MPB|1980",
            "Cabeça Dinossauro|Titãs|MPB|1986", "Sobre Todas e Qualquer Uma|Cássia Eller|MPB|1997",
            "Adriana Partimpim|Adriana Calcanhotto|MPB|2004", "Maritmo|Adriana Calcanhotto|MPB|1998",
            "Vento|Los Hermanos|MPB|2001", "4|Los Hermanos|MPB|2005",
            "Cê|Caetano Veloso|MPB|2006", "Zii e Zie|Caetano Veloso|MPB|2009",
            "Língua|Língua de Trapo|MPB|1986", "Bicho|Gal Costa|MPB|1977",
            "Índia|Gal Costa|MPB|1973", "Rubi|Maria Bethânia|MPB|1983",
            "Clube da Esquina 2|Milton Nascimento|MPB|1978", "Pássaro|Milton Nascimento|MPB|1981",
            "Luz|Djavan|MPB|1982", "Seduzir|Djavan|MPB|1981",
            "A Voz e o Violão|João Gilberto|MPB|2000", "João Gilberto|João Gilberto|MPB|1973",
            "Tanto Tempo|Bebel Gilberto|MPB|2000", "Casa|Rodrigo Amarante|MPB|2013",
            "Cavalo|Rodrigo Amarante|MPB|2013", "Nó na Orelha|Criolo|MPB|2011",
            "Convoque Seu Buda|Criolo|MPB|2014", "Sobre Crianças, Quadris, Pesadelos e Lições de Casa|Emicida|MPB|2015",
            "AmarElo|Emicida|MPB|2019", "Ladrão|Djonga|MPB|2019",
            "Oloko|BaianaSystem|MPB|2016", "Duas Cidades|BaianaSystem|MPB|2016",
            "Baião de Viramundo|Elba Ramalho|MPB|1982", "Eu Quero É Botar Meu Bloco na Rua|Sérgio Sampaio|MPB|1973",
            "Sinceramente|Jorge Vercillo|MPB|2000", "Com Você|Marisa Monte|MPB|1991",
            "Memórias, Crônicas e Declarações de Amor|Marisa Monte|MPB|2000", "Universo ao Meu Redor|Marisa Monte|MPB|2006",
            "O Que Você Quer Saber de Verdade|Marisa Monte|MPB|2011", "A Mulher do Fim do Mundo|Elza Soares|MPB|2015",
            "Deus é Mulher|Elza Soares|MPB|2018", "Planeta Fome|Elza Soares|MPB|2019",
            "Dancê|Pato Fu|MPB|2015", "Televisão de Cachorro|Pato Fu|MPB|1998",
            "Ventura|Los Hermanos|MPB|2003", "Bloco do Eu Sozinho|Los Hermanos|MPB|2001",
            "Concreto|Céu|MPB|2005", "Tropix|Céu|MPB|2016",
            "Amor, Palavra de Ordem|Tulipa Ruiz|MPB|2017", "Efêmera|Tulipa Ruiz|MPB|2010",
            "Nó|Letrux|MPB|2017", "Letrux em Noite de Climão|Letrux|MPB|2017",
            "A Cor do Som|A Cor do Som|MPB|1977", "Navegante|Dori Caymmi|MPB|2004",
            "O Som Brasileiro|Erasmo Carlos|MPB|1971", "Carlos, Erasmo|Erasmo Carlos|MPB|1971",
            "Krig-ha, Bandolo!|Raul Seixas|MPB|1973", "Novo Aeon|Raul Seixas|MPB|1975",
            "Há 10 Mil Anos Atrás|Raul Seixas|MPB|1976",
            "A Sétima Efervescência|Júpiter Maçã|Indie Rock|1997", "Plastic Soda|Júpiter Maçã|Indie Rock|1999",
            "Hisscivilization|Mombojó|Indie Rock|2004", "Nadadenovo|Mombojó|Indie Rock|2008",
            "Amor de Fake|Mombojó|Indie Rock|2014", "O Futuro|Supercordas|Indie Rock|2005",
            "Seres Verdes ao Redor|Supercordas|Indie Rock|2006", "Canções de Apartamento|Cidadão Quem|Indie Rock|1996",
            "A Sombra de Nós Dois|Cidadão Quem|Indie Rock|2000", "Rockz|Móveis Coloniais de Acaju|Indie Rock|2005",
            "C mpl te|Móveis Coloniais de Acaju|Indie Rock|2009", "De Lá Até Aqui|Móveis Coloniais de Acaju|Indie Rock|2013",
            "O Rio, a Cidade, a Árvore|Boogarins|Indie Rock|2013", "Manual|Boogarins|Indie Rock|2015",
            "Lá Vem a Morte|Boogarins|Indie Rock|2017", "Sombrou Dúvida|Boogarins|Indie Rock|2019",
            "As Plantas Que Curam|Boogarins|Indie Rock|2012", "A Mulher do Sol|O Terno|Indie Rock|2012",
            "O Terno|O Terno|Indie Rock|2014", "Melhor do Que Parece|O Terno|Indie Rock|2016",
            "Atrás/Além|O Terno|Indie Rock|2019", "Mortal|O Terno|Indie Rock|2022",
            "A Mágica|Baleia|Indie Rock|2013", "Atlas|Baleia|Indie Rock|2016",
            "Madrugada|Maglore|Indie Rock|2013", "III|Maglore|Indie Rock|2015",
            "Veroz|Maglore|Indie Rock|2017", "Todas as Bandeiras|Maglore|Indie Rock|2022",
            "Canções de Amor|Vivendo do Ócio|Indie Rock|2008", "O Pensamento É um Ímã|Vivendo do Ócio|Indie Rock|2012",
            "Selva Mundo|Vivendo do Ócio|Indie Rock|2015", "Amanhã|Scalene|Indie Rock|2015",
            "Éter|Scalene|Indie Rock|2017", "Respiro|Scalene|Indie Rock|2019",
            "O Mais Cruel dos Sonhos|Vanguart|Indie Rock|2007", "Boa Parte de Mim Vai Embora|Vanguart|Indie Rock|2011",
            "Muito Mais Que o Amor|Vanguart|Indie Rock|2013", "Beijo Estranho|Vanguart|Indie Rock|2017",
            "Violeta|Terno Rei|Indie Rock|2019", "Gêmeos|Terno Rei|Indie Rock|2022",
            "Casa das Janelas|Terno Rei|Indie Rock|2024", "Esquiva|Carne Doce|Indie Rock|2014",
            "Princesa|Carne Doce|Indie Rock|2016", "Tônus|Carne Doce|Indie Rock|2018",
            "Interior|Carne Doce|Indie Rock|2020", "Cura|Carne Doce|Indie Rock|2023",
            "Olhos Coloridos|Far From Alaska|Indie Rock|2014", "Unlikely|Far From Alaska|Indie Rock|2017",
            "Com Prazer|Plutão Já Foi Planeta|Indie Rock|2014", "A Última Palavra Feche a Porta|Plutão Já Foi Planeta|Indie Rock|2017",
            "RivoTrio|Riviera|Indie Rock|2015", "Furta-Cor|Riviera|Indie Rock|2019",
            "Em Busca da Viagem|Wry|Indie Rock|2000", "Whales and Sharks|Wry|Indie Rock|2004",
            "Nó|Wry|Indie Rock|2006", "Cores|Pitty|Indie Rock|2003",
            "Anacrônico|Pitty|Indie Rock|2005", "Chiaroscuro|Pitty|Indie Rock|2009",
            "Setevidas|Pitty|Indie Rock|2014", "Admirável Chip Novo|Pitty|Indie Rock|2003",
            "A Revolta dos Dândis|Engenheiros do Hawaii|Indie Rock|1987", "Ouça o Que Eu Digo: Não Ouça Ninguém|Engenheiros do Hawaii|Indie Rock|1988",
            "Gessinger, Licks & Maltz|Engenheiros do Hawaii|Indie Rock|1992", "Surfando Karmas & DNA|Engenheiros do Hawaii|Indie Rock|2002",
            "Cinema|Cachorro Grande|Indie Rock|2004", "Pista Livre|Cachorro Grande|Indie Rock|2005",
            "Todos os Tempos|Cachorro Grande|Indie Rock|2007", "Baixo Augusta|Cachorro Grande|Indie Rock|2011",
            "MTV ao Vivo|Cachorro Grande|Indie Rock|2008", "Longe|Moptop|Indie Rock|2006",
            "Good Times|Moptop|Indie Rock|2008", "The Simple Life|Moptop|Indie Rock|2012",
            "Nó na Garganta|Zimbra|Indie Rock|2012", "Azul|Zimbra|Indie Rock|2016",
            "Verniz|Zimbra|Indie Rock|2019", "Astonishing|Black Drawing Chalks|Indie Rock|2007",
            "Life Is a Big Holiday for Us|Black Drawing Chalks|Indie Rock|2009", "Dawn|Black Drawing Chalks|Indie Rock|2012",
            "Skank|Skank|Pop Brasileiro|1993", "Calango|Skank|Pop Brasileiro|1994",
            "O Samba Poconé|Skank|Pop Brasileiro|1996", "Maquinarama|Skank|Pop Brasileiro|2000",
            "Cosmotron|Skank|Pop Brasileiro|2003", "Estandarte|Skank|Pop Brasileiro|2008",
            "Samba|Skank|Pop Brasileiro|2014", "Acústico MTV|Skank|Pop Brasileiro|2001",
            "Titãs|Titãs|Pop Brasileiro|1984", "Jesus Não Tem Dentes no País dos Banguelas|Titãs|Pop Brasileiro|1987",
            "Õ Blésq Blom|Titãs|Pop Brasileiro|1989", "Tudo ao Mesmo Tempo Agora|Titãs|Pop Brasileiro|1991",
            "Titanomaquia|Titãs|Pop Brasileiro|1993", "Acústico MTV|Titãs|Pop Brasileiro|1997",
            "Volume Dois|Titãs|Pop Brasileiro|1998", "A Melhor Banda de Todos os Tempos da Última Semana|Titãs|Pop Brasileiro|2001",
            "Cabeça Dinossauro|Titãs|Pop Brasileiro|1986", "As Quatro Estações|Legião Urbana|Pop Brasileiro|1989",
            "Legião Urbana|Legião Urbana|Pop Brasileiro|1985", "Dois|Legião Urbana|Pop Brasileiro|1986",
            "Que País É Este|Legião Urbana|Pop Brasileiro|1987", "V|Legião Urbana|Pop Brasileiro|1991",
            "O Descobrimento do Brasil|Legião Urbana|Pop Brasileiro|1993", "A Tempestade|Legião Urbana|Pop Brasileiro|1996",
            "Acústico MTV|Legião Urbana|Pop Brasileiro|1999", "Os Paralamas do Sucesso|Paralamas do Sucesso|Pop Brasileiro|1983",
            "O Passo do Lui|Paralamas do Sucesso|Pop Brasileiro|1984", "Selvagem?|Paralamas do Sucesso|Pop Brasileiro|1986",
            "Bora-Bora|Paralamas do Sucesso|Pop Brasileiro|1988", "Big Bang|Paralamas do Sucesso|Pop Brasileiro|1989",
            "Severino|Paralamas do Sucesso|Pop Brasileiro|1994", "Nove Luas|Paralamas do Sucesso|Pop Brasileiro|1996",
            "Hey Na Na|Paralamas do Sucesso|Pop Brasileiro|1998", "Acústico MTV|Paralamas do Sucesso|Pop Brasileiro|1999",
            "Imã|Kid Abelha|Pop Brasileiro|1984", "Tomate|Kid Abelha|Pop Brasileiro|1987",
            "Tudo é Permitido|Kid Abelha|Pop Brasileiro|1991", "Iê Iê Iê|Kid Abelha|Pop Brasileiro|2009",
            "Acústico MTV|Kid Abelha|Pop Brasileiro|2002", "Puro|Pato Fu|Pop Brasileiro|2000",
            "Ruído Rosa|Pato Fu|Pop Brasileiro|2001", "Toda Cura para Todo Mal|Pato Fu|Pop Brasileiro|2005",
            "Daqui Pro Futuro|Pato Fu|Pop Brasileiro|2007", "Música de Brinquedo|Pato Fu|Pop Brasileiro|2010",
            "Música de Brinquedo 2|Pato Fu|Pop Brasileiro|2017", "Admirável Chip Novo|Pitty|Pop Brasileiro|2003",
            "Dois|Nando Reis|Pop Brasileiro|2000", "Infernal|Nando Reis|Pop Brasileiro|2001",
            "A Letra A|Nando Reis|Pop Brasileiro|2003", "Sim e Não|Nando Reis|Pop Brasileiro|2006",
            "Drês|Nando Reis|Pop Brasileiro|2009", "Jardim-Pomar|Nando Reis|Pop Brasileiro|2016",
            "Acústico MTV|Cássia Eller|Pop Brasileiro|2001", "Com Você Meu Mundo Ficaria Completo|Cássia Eller|Pop Brasileiro|1999",
            "Cássia Eller|Cássia Eller|Pop Brasileiro|1994", "Veneno Antimonotonia|Cássia Eller|Pop Brasileiro|1997",
            "Mais|Marisa Monte|Pop Brasileiro|1991", "Verde, Anil, Amarelo, Cor-de-Rosa e Carvão|Marisa Monte|Pop Brasileiro|1994",
            "Infinito Particular|Marisa Monte|Pop Brasileiro|2006", "Portas|Marisa Monte|Pop Brasileiro|2021",
            "Cheiro de Amor|Maria Gadú|Pop Brasileiro|2009", "Mais Uma Página|Maria Gadú|Pop Brasileiro|2011",
            "Guela|Maria Gadú|Pop Brasileiro|2015", "Esquadros|Adriana Calcanhotto|Pop Brasileiro|1992",
            "A Fábrica do Poema|Adriana Calcanhotto|Pop Brasileiro|1994", "Público|Adriana Calcanhotto|Pop Brasileiro|2000",
            "Futuras Instalações|Adriana Calcanhotto|Pop Brasileiro|2006", "Olho de Peixe|Lenine|Pop Brasileiro|1993",
            "Na Pressão|Lenine|Pop Brasileiro|1999", "Falange Canibal|Lenine|Pop Brasileiro|2001",
            "In Cité|Lenine|Pop Brasileiro|2004", "Chão|Lenine|Pop Brasileiro|2011",
            "Carbono|Lenine|Pop Brasileiro|2015", "Luz|Toni Garrido|Pop Brasileiro|2001",
            "Acústico MTV|Cidade Negra|Pop Brasileiro|2002", "Sobre Todas e Qualquer Uma|Cássia Eller|Pop Brasileiro|1997",
            "O Segundo Sol|Cássia Eller|Pop Brasileiro|1999", "Vô Imbolá|Zeca Baleiro|Pop Brasileiro|1999",
            "Pet Shop Mundo Cão|Zeca Baleiro|Pop Brasileiro|2002", "Baladas do Asfalto|Zeca Baleiro|Pop Brasileiro|2005",
            "O Coração do Homem-Bomba|Zeca Baleiro|Pop Brasileiro|2008", "O Amor no Caos|Zeca Baleiro|Pop Brasileiro|2019",
            "A Mulher do Fim do Mundo|Elza Soares|Pop Brasileiro|2015", "Pra Sempre|Wanessa Camargo|Pop Brasileiro|2000",
            "Marília Mendonça|Marília Mendonça|Pop Brasileiro|2016", "Todos os Cantos|Marília Mendonça|Pop Brasileiro|2019",
            "Dois Enamorados|Sandy & Junior|Pop Brasileiro|1997", "As Quatro Estações|Sandy & Junior|Pop Brasileiro|1999",
            "Sandy e Junior|Sandy & Junior|Pop Brasileiro|2001", "Acústico MTV|Sandy & Junior|Pop Brasileiro|2007"
    };

    private final DiscoRepository discoRepository;
    private final ClienteRepository clienteRepository;
    private final LocacaoRepository locacaoRepository;

    public DataLoader(DiscoRepository discoRepository, ClienteRepository clienteRepository,
                      LocacaoRepository locacaoRepository) {
        this.discoRepository = discoRepository;
        this.clienteRepository = clienteRepository;
        this.locacaoRepository = locacaoRepository;
    }

    @Override
    public void run(String... args) {
        Disco clubeDaEsquina = null;
        Disco construcao = null;
        for (int i = 0; i < ALBUNS.length; i++) {
            String[] dados = ALBUNS[i].split("\\|");
            Disco disco = disco(dados[0], dados[1], dados[2], Integer.parseInt(dados[3]),
                    String.format("LD-%03d", i + 1), BigDecimal.valueOf(6.50 + (i % 8) * 0.75).toPlainString());
            if (i == 0) clubeDaEsquina = disco;
            if (i == 1) construcao = disco;
        }

        Cliente ana = cliente("Ana Souza", "ana@email.com");
        Cliente bruno = cliente("Bruno Lima", "bruno@email.com");
        cliente("Carla Mendes", "carla@email.com");

        locacao(clubeDaEsquina, ana, 12); // atrasada: previsão era há 7 dias
        locacao(construcao, bruno, 1);    // em dia
    }

    private Disco disco(String titulo, String artista, String genero, int ano, String codigo, String diaria) {
        Disco d = new Disco();
        d.setTitulo(titulo);
        d.setArtista(artista);
        d.setGenero(genero);
        d.setAnoLancamento(ano);
        d.setCodigoCatalogo(codigo);
        d.setValorDiaria(new BigDecimal(diaria));
        return discoRepository.save(d);
    }

    private Cliente cliente(String nome, String email) {
        Cliente c = new Cliente();
        c.setNome(nome);
        c.setEmail(email);
        return clienteRepository.save(c);
    }

    private void locacao(Disco disco, Cliente cliente, int diasAtras) {
        LocalDate inicio = LocalDate.now().minusDays(diasAtras);
        Locacao l = new Locacao();
        l.setDisco(disco);
        l.setCliente(cliente);
        l.setDataLocacao(inicio);
        l.setDataDevolucaoPrevista(inicio.plusDays(5));
        l.setValorLocacao(disco.getValorDiaria().multiply(BigDecimal.valueOf(5)));
        l.setValorMulta(BigDecimal.ZERO);
        l.setStatus(StatusLocacao.EM_ANDAMENTO);
        locacaoRepository.save(l);
    }
}
