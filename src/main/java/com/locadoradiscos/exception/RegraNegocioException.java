package com.locadoradiscos.exception;

/** Violação de regra de negócio ou de unicidade (HTTP 409). */
public class RegraNegocioException extends RuntimeException {

    public RegraNegocioException(String mensagem) {
        super(mensagem);
    }
}
