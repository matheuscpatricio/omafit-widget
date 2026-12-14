const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export type HiringSubmission = {
  subject: string;
  text: string;
  candidateEmail: string;
  candidateName: string;
  responseId: string;
};

export function sanitizeHiringField(value: unknown, maxLength: number): string {
  return String(value || '')
    .replace(/[\r\n]+/g, ' ')
    .trim()
    .slice(0, maxLength);
}

export function parseHiringSubmission(body: {
  subject?: unknown;
  text?: unknown;
  candidate_email?: unknown;
  candidate_name?: unknown;
  response_id?: unknown;
}): HiringSubmission | null {
  const subject = sanitizeHiringField(body.subject, 180);
  const text = String(body.text || '').trim().slice(0, 20000);
  const candidateEmail = sanitizeHiringField(body.candidate_email, 320).toLowerCase();
  const candidateName = sanitizeHiringField(body.candidate_name, 160);
  const responseId = sanitizeHiringField(body.response_id, 80);

  if (!subject || !text || !EMAIL_PATTERN.test(candidateEmail)) return null;
  if (text.length < 20) return null;

  return { subject, text, candidateEmail, candidateName, responseId };
}
