import { describe, expect, it } from 'vitest';
import { parseHiringSubmission } from './hiringSubmissionGuard';

describe('parseHiringSubmission', () => {
  it('aceita um envio curto e válido', () => {
    const parsed = parseHiringSubmission({
      subject: 'Etapa 2',
      text: 'Resposta longa o suficiente para o formulário.',
      candidate_email: 'Ana@Example.com',
      candidate_name: 'Ana',
    });
    expect(parsed?.candidateEmail).toBe('ana@example.com');
    expect(parsed?.candidateName).toBe('Ana');
  });

  it('remove quebras de linha do assunto e recusa e-mail inválido', () => {
    const parsed = parseHiringSubmission({
      subject: 'Oi\r\nBcc: outro@evil.com',
      text: 'Resposta longa o suficiente para o formulário.',
      candidate_email: 'ana@example.com',
    });
    expect(parsed?.subject).toBe('Oi Bcc: outro@evil.com');
    expect(parseHiringSubmission({
      subject: 'Etapa 2',
      text: 'Resposta longa o suficiente para o formulário.',
      candidate_email: 'nao-e-email',
    })).toBeNull();
  });
});
