import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Lock, Eye, FileText } from 'lucide-react';
import { OmafitLogo } from './landing/OmafitLogo';

type PublicLocale = 'pt' | 'en' | 'es';

const detectPublicLocale = (): PublicLocale => {
  if (typeof window === 'undefined') return 'pt';
  const raw = (navigator.language || '').toLowerCase();
  if (raw.startsWith('es')) return 'es';
  if (raw.startsWith('en')) return 'en';
  return 'pt';
};

const privacyTranslations: Record<PublicLocale, Record<string, string>> = {
  pt: {
    back: 'Voltar',
    title: 'Política de Privacidade',
    updatedAt: 'Última atualização: 8 de dezembro de 2026',
    introTitle: 'Introdução',
    introText: 'A Omafit ("nós", "nosso" ou "nos") está comprometida em proteger sua privacidade. Esta Política de Privacidade explica como coletamos, usamos, divulgamos e protegemos suas informações quando você usa nossa plataforma de try-on virtual com inteligência artificial.',
    collectTitle: 'Informações que Coletamos',
    accountInfo: 'Informações de Conta',
    accountItem1: 'Nome e e-mail',
    accountItem2: 'Informações de pagamento (processadas por terceiros seguros)',
    accountItem3: 'Informações da loja (URL da Shopify, Nuvemshop, etc.)',
    usageData: 'Dados de Uso',
    usageItem1: 'Imagens enviadas para try-on virtual',
    usageItem2: 'Produtos cadastrados',
    usageItem3: 'Análises e métricas de uso',
    usageItem4: 'Logs de acesso e atividades',
    usageItem5: 'Altura, peso, idade informada, medidas estimadas e tamanho recomendado, para calcular o tamanho e melhorar a recomendação',
    technicalInfo: 'Informações Técnicas',
    technicalItem1: 'Endereço IP',
    technicalItem2: 'Tipo de navegador e dispositivo',
    technicalItem3: 'Cookies e tecnologias similares',
    useTitle: 'Como Usamos suas Informações',
    useItem1: 'Fornecer e manter nossos serviços de try-on virtual',
    useItem2: 'Processar transações e gerenciar assinaturas',
    useItem3: 'Melhorar e personalizar sua experiência',
    useItem4: 'Enviar notificações importantes sobre o serviço',
    useItem5: 'Analisar uso e tendências para melhorar a plataforma',
    useItem6: 'Detectar e prevenir fraudes e abusos',
    useItem7: 'Cumprir obrigações legais',
    useItem8: 'Estimar medidas corporais e recomendar tamanho a partir da altura, do peso e, quando houver, da foto',
    imageTitle: 'Processamento de Imagens',
    imageText: 'As imagens enviadas para try-on virtual são processadas por nossa IA e parceiros tecnológicos. Nós:',
    imageItem1: 'Não vendemos ou compartilhamos imagens pessoais com terceiros para marketing',
    imageItem2: 'Apagamos a foto de quem prova e o resultado do provador ligado a essa foto em até 48 horas',
    imageItem3: 'Implementamos medidas de segurança para proteger suas imagens',
    imageItem4: 'Você pode solicitar a exclusão de suas imagens a qualquer momento',
    sharingTitle: 'Compartilhamento de Dados',
    sharingText: 'Compartilhamos suas informações apenas nas seguintes situações:',
    sharingItem1: 'Processadores de Pagamento:',
    sharingItem1Desc: 'Stripe para processar pagamentos de forma segura',
    sharingItem2: 'Provedores de IA:',
    sharingItem2Desc: 'Serviços de processamento de imagens (com proteção de dados)',
    sharingItem3: 'Infraestrutura:',
    sharingItem3Desc: 'Supabase para armazenamento seguro de dados',
    sharingItem4: 'Requisitos Legais:',
    sharingItem4Desc: 'Quando exigido por lei ou para proteger nossos direitos',
    securityTitle: 'Segurança de Dados',
    securityText: 'Implementamos medidas técnicas e organizacionais para proteger suas informações:',
    securityItem1: 'Criptografia de dados em trânsito e em repouso',
    securityItem2: 'Controle de acesso baseado em funções (RBAC)',
    securityItem3: 'Monitoramento contínuo de segurança',
    securityItem4: 'Auditorias regulares de segurança',
    securityItem5: 'Políticas de segurança de nível Row Level Security (RLS)',
    rightsTitle: 'Seus Direitos (LGPD)',
    rightsText: 'De acordo com a Lei Geral de Proteção de Dados (LGPD), você tem direito a:',
    rightsItem1: 'Confirmar a existência de tratamento de dados',
    rightsItem2: 'Acessar seus dados pessoais',
    rightsItem3: 'Corrigir dados incompletos, inexatos ou desatualizados',
    rightsItem4: 'Solicitar a anonimização, bloqueio ou eliminação de dados',
    rightsItem5: 'Solicitar a portabilidade dos dados',
    rightsItem6: 'Revogar consentimento',
    rightsItem7: 'Solicitar informações sobre compartilhamento de dados',
    rightsContact: 'Para exercer seus direitos, entre em contato conosco em:',
    retentionTitle: 'Retenção de Dados',
    retentionText: 'Mantemos as informações de conta pelo tempo necessário para fornecer o serviço e cumprir obrigações legais. Fotos de quem prova a roupa, e o resultado do provador gerado a partir delas, são apagados em até 48 horas. Altura, peso e medidas estimadas podem permanecer nas estatísticas da loja sem a foto.',
    cookiesTitle: 'Cookies',
    cookiesText: 'Utilizamos cookies e tecnologias similares para melhorar sua experiência, analisar o uso da plataforma e personalizar conteúdo. Você pode gerenciar preferências de cookies nas configurações do seu navegador.',
    minorsTitle: 'Privacidade de Menores',
    minorsText: 'Nossa plataforma não é destinada a menores de 18 anos. Não coletamos intencionalmente informações de menores. Se você acredita que coletamos dados de um menor, entre em contato conosco imediatamente.',
    changesTitle: 'Alterações nesta Política',
    changesText: 'Podemos atualizar esta Política de Privacidade periodicamente. Notificaremos você sobre mudanças significativas por e-mail ou por meio de um aviso em nossa plataforma.',
    contactTitle: 'Contato',
    contactText: 'Se você tiver dúvidas sobre esta Política de Privacidade ou sobre como tratamos seus dados, entre em contato:',
    emailLabel: 'E-mail:',
  },
  en: {
    back: 'Back',
    title: 'Privacy Policy',
    updatedAt: 'Last updated: December 8, 2026',
    introTitle: 'Introduction',
    introText: 'Omafit ("we", "our" or "us") is committed to protecting your privacy. This Privacy Policy explains how we collect, use, disclose and protect your information when you use our AI-powered virtual try-on platform.',
    collectTitle: 'Information We Collect',
    accountInfo: 'Account Information',
    accountItem1: 'Name and email',
    accountItem2: 'Payment information (processed by secure third parties)',
    accountItem3: 'Store information (Shopify URL, Nuvemshop, etc.)',
    usageData: 'Usage Data',
    usageItem1: 'Images uploaded for virtual try-on',
    usageItem2: 'Registered products',
    usageItem3: 'Usage analytics and metrics',
    usageItem4: 'Access and activity logs',
    usageItem5: 'Height, weight, stated age, estimated measurements and recommended size, used to calculate size and improve the recommendation',
    technicalInfo: 'Technical Information',
    technicalItem1: 'IP address',
    technicalItem2: 'Browser and device type',
    technicalItem3: 'Cookies and similar technologies',
    useTitle: 'How We Use Your Information',
    useItem1: 'Provide and maintain our virtual try-on services',
    useItem2: 'Process transactions and manage subscriptions',
    useItem3: 'Improve and personalize your experience',
    useItem4: 'Send important service notifications',
    useItem5: 'Analyze usage and trends to improve the platform',
    useItem6: 'Detect and prevent fraud and abuse',
    useItem7: 'Comply with legal obligations',
    useItem8: 'Estimate body measurements and recommend a size from height, weight and, when provided, a photo',
    imageTitle: 'Image Processing',
    imageText: 'Images uploaded for virtual try-on are processed by our AI and technology partners. We:',
    imageItem1: 'Do not sell or share personal images with third parties for marketing',
    imageItem2: 'We delete the shopper photo and the try-on result made from it within 48 hours',
    imageItem3: 'Implement security measures to protect your images',
    imageItem4: 'You can request image deletion at any time',
    sharingTitle: 'Data Sharing',
    sharingText: 'We share your information only in the following situations:',
    sharingItem1: 'Payment Processors:',
    sharingItem1Desc: 'Stripe to process payments securely',
    sharingItem2: 'AI Providers:',
    sharingItem2Desc: 'Image processing services (with data protection)',
    sharingItem3: 'Infrastructure:',
    sharingItem3Desc: 'Supabase for secure data storage',
    sharingItem4: 'Legal Requirements:',
    sharingItem4Desc: 'When required by law or to protect our rights',
    securityTitle: 'Data Security',
    securityText: 'We implement technical and organizational measures to protect your information:',
    securityItem1: 'Data encryption in transit and at rest',
    securityItem2: 'Role-based access control (RBAC)',
    securityItem3: 'Continuous security monitoring',
    securityItem4: 'Regular security audits',
    securityItem5: 'Row Level Security (RLS) policies',
    rightsTitle: 'Your Rights (LGPD)',
    rightsText: 'Under the Brazilian General Data Protection Law (LGPD), you have the right to:',
    rightsItem1: 'Confirm the existence of data processing',
    rightsItem2: 'Access your personal data',
    rightsItem3: 'Correct incomplete, inaccurate or outdated data',
    rightsItem4: 'Request anonymization, blocking or deletion of data',
    rightsItem5: 'Request data portability',
    rightsItem6: 'Revoke consent',
    rightsItem7: 'Request information about data sharing',
    rightsContact: 'To exercise your rights, contact us at:',
    retentionTitle: 'Data Retention',
    retentionText: 'We keep account information for as long as needed to provide the service and meet legal obligations. Shopper photos, and try-on results made from those photos, are deleted within 48 hours. Height, weight and estimated measurements may remain in store statistics without the photo.',
    cookiesTitle: 'Cookies',
    cookiesText: 'We use cookies and similar technologies to improve your experience, analyze platform usage and personalize content. You can manage cookie preferences in your browser settings.',
    minorsTitle: 'Children Privacy',
    minorsText: 'Our platform is not intended for individuals under 18 years old. We do not knowingly collect data from minors. If you believe we collected such data, please contact us immediately.',
    changesTitle: 'Changes to this Policy',
    changesText: 'We may update this Privacy Policy periodically. We will notify you of significant changes by email or through a notice on our platform.',
    contactTitle: 'Contact',
    contactText: 'If you have questions about this Privacy Policy or how we handle your data, contact us:',
    emailLabel: 'Email:',
  },
  es: {
    back: 'Volver',
    title: 'Política de Privacidad',
    updatedAt: 'Última actualización: 8 de diciembre de 2026',
    introTitle: 'Introducción',
    introText: 'Omafit ("nosotros", "nuestro" o "nos") está comprometida con la protección de tu privacidad. Esta Política de Privacidad explica cómo recopilamos, usamos, divulgamos y protegemos tu información cuando usas nuestra plataforma de probador virtual con IA.',
    collectTitle: 'Información que Recopilamos',
    accountInfo: 'Información de Cuenta',
    accountItem1: 'Nombre y correo',
    accountItem2: 'Información de pago (procesada por terceros seguros)',
    accountItem3: 'Información de la tienda (URL de Shopify, Nuvemshop, etc.)',
    usageData: 'Datos de Uso',
    usageItem1: 'Imágenes enviadas para el probador virtual',
    usageItem2: 'Productos registrados',
    usageItem3: 'Análisis y métricas de uso',
    usageItem4: 'Registros de acceso y actividad',
    usageItem5: 'Altura, peso, edad informada, medidas estimadas y talla recomendada, para calcular la talla y mejorar la recomendación',
    technicalInfo: 'Información Técnica',
    technicalItem1: 'Dirección IP',
    technicalItem2: 'Tipo de navegador y dispositivo',
    technicalItem3: 'Cookies y tecnologías similares',
    useTitle: 'Cómo Usamos tu Información',
    useItem1: 'Proveer y mantener nuestros servicios de probador virtual',
    useItem2: 'Procesar transacciones y gestionar suscripciones',
    useItem3: 'Mejorar y personalizar tu experiencia',
    useItem4: 'Enviar notificaciones importantes del servicio',
    useItem5: 'Analizar uso y tendencias para mejorar la plataforma',
    useItem6: 'Detectar y prevenir fraudes y abusos',
    useItem7: 'Cumplir obligaciones legales',
    useItem8: 'Estimar medidas corporales y recomendar talla a partir de la altura, el peso y, cuando haya, la foto',
    imageTitle: 'Procesamiento de Imágenes',
    imageText: 'Las imágenes enviadas para el probador virtual son procesadas por nuestra IA y socios tecnológicos. Nosotros:',
    imageItem1: 'No vendemos ni compartimos imágenes personales con terceros para marketing',
    imageItem2: 'Borramos la foto de quien prueba y el resultado del probador hecho con esa foto en un máximo de 48 horas',
    imageItem3: 'Implementamos medidas de seguridad para proteger tus imágenes',
    imageItem4: 'Puedes solicitar la eliminación de tus imágenes en cualquier momento',
    sharingTitle: 'Compartición de Datos',
    sharingText: 'Compartimos tu información solo en las siguientes situaciones:',
    sharingItem1: 'Procesadores de Pago:',
    sharingItem1Desc: 'Stripe para procesar pagos de forma segura',
    sharingItem2: 'Proveedores de IA:',
    sharingItem2Desc: 'Servicios de procesamiento de imágenes (con protección de datos)',
    sharingItem3: 'Infraestructura:',
    sharingItem3Desc: 'Supabase para almacenamiento seguro de datos',
    sharingItem4: 'Requisitos Legales:',
    sharingItem4Desc: 'Cuando lo exige la ley o para proteger nuestros derechos',
    securityTitle: 'Seguridad de Datos',
    securityText: 'Implementamos medidas técnicas y organizativas para proteger tu información:',
    securityItem1: 'Cifrado de datos en tránsito y en reposo',
    securityItem2: 'Control de acceso basado en roles (RBAC)',
    securityItem3: 'Monitoreo continuo de seguridad',
    securityItem4: 'Auditorías regulares de seguridad',
    securityItem5: 'Políticas Row Level Security (RLS)',
    rightsTitle: 'Tus Derechos (LGPD)',
    rightsText: 'De acuerdo con la Ley General de Protección de Datos de Brasil (LGPD), tienes derecho a:',
    rightsItem1: 'Confirmar la existencia del tratamiento de datos',
    rightsItem2: 'Acceder a tus datos personales',
    rightsItem3: 'Corregir datos incompletos, inexactos o desactualizados',
    rightsItem4: 'Solicitar anonimización, bloqueo o eliminación de datos',
    rightsItem5: 'Solicitar portabilidad de datos',
    rightsItem6: 'Revocar consentimiento',
    rightsItem7: 'Solicitar información sobre compartición de datos',
    rightsContact: 'Para ejercer tus derechos, contáctanos en:',
    retentionTitle: 'Retención de Datos',
    retentionText: 'Conservamos los datos de cuenta el tiempo necesario para prestar el servicio y cumplir obligaciones legales. Las fotos de quien prueba, y el resultado del probador generado a partir de ellas, se borran en un máximo de 48 horas. Altura, peso y medidas estimadas pueden quedar en las estadísticas de la tienda sin la foto.',
    cookiesTitle: 'Cookies',
    cookiesText: 'Usamos cookies y tecnologías similares para mejorar tu experiencia, analizar el uso de la plataforma y personalizar contenido. Puedes gestionar las preferencias de cookies en la configuración de tu navegador.',
    minorsTitle: 'Privacidad de Menores',
    minorsText: 'Nuestra plataforma no está destinada a menores de 18 años. No recopilamos intencionalmente datos de menores. Si crees que recopilamos estos datos, contáctanos de inmediato.',
    changesTitle: 'Cambios en esta Política',
    changesText: 'Podemos actualizar esta Política de Privacidad periódicamente. Te notificaremos cambios significativos por correo electrónico o mediante un aviso en nuestra plataforma.',
    contactTitle: 'Contacto',
    contactText: 'Si tienes dudas sobre esta Política de Privacidad o sobre cómo tratamos tus datos, contáctanos:',
    emailLabel: 'Correo:',
  }
};

export function PrivacyPolicyPage() {
  const navigate = useNavigate();
  const locale = detectPublicLocale();
  const t = privacyTranslations[locale];

  return (
    <div className="landing-page min-h-screen bg-oma-canvas text-oma-cream antialiased">
      <header className="border-b border-oma-line/40 bg-oma-elevated/95 shadow-[0_8px_30px_-12px_rgba(0,0,0,0.35)] backdrop-blur-xl">
        <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
          <button
            type="button"
            onClick={() => navigate('/')}
            className="mb-6 flex items-center gap-2 text-sm font-medium text-oma-muted transition-colors hover:text-oma-cream"
          >
            <ArrowLeft className="h-5 w-5 shrink-0" />
            <span>{t.back}</span>
          </button>
          <div className="flex flex-wrap items-center gap-4 sm:gap-5">
            <div className="rounded-2xl border border-oma-line/40 bg-oma-canvas/60 p-3 shadow-inner">
              <OmafitLogo variant="onDark" />
            </div>
            <div className="min-w-0">
              <h1 className="text-3xl font-semibold tracking-tight text-oma-cream sm:text-4xl">{t.title}</h1>
              <p className="mt-1 text-sm text-oma-muted">{t.updatedAt}</p>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="space-y-10 rounded-2xl border border-oma-line/40 bg-oma-elevated/90 p-6 shadow-elegant backdrop-blur-sm sm:p-8 sm:space-y-12">

          {/* Introduction */}
          <section>
            <div className="mb-4 flex items-center gap-3">
              <FileText className="h-6 w-6 shrink-0 text-oma-accent" />
              <h2 className="text-2xl font-semibold tracking-tight text-oma-cream">{t.introTitle}</h2>
            </div>
            <p className="leading-relaxed text-oma-muted">{t.introText}</p>
          </section>

          {/* Information Collection */}
          <section>
            <div className="mb-4 flex items-center gap-3">
              <Eye className="h-6 w-6 shrink-0 text-oma-accent" />
              <h2 className="text-2xl font-semibold tracking-tight text-oma-cream">{t.collectTitle}</h2>
            </div>
            <div className="space-y-5">
              <div>
                <h3 className="mb-2 text-lg font-semibold text-oma-cream">{t.accountInfo}</h3>
                <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
                  <li>{t.accountItem1}</li>
                  <li>{t.accountItem2}</li>
                  <li>{t.accountItem3}</li>
                </ul>
              </div>

              <div>
                <h3 className="mb-2 text-lg font-semibold text-oma-cream">{t.usageData}</h3>
                <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
                  <li>{t.usageItem1}</li>
                  <li>{t.usageItem2}</li>
                  <li>{t.usageItem3}</li>
                  <li>{t.usageItem4}</li>
                  <li>{t.usageItem5}</li>
                </ul>
              </div>

              <div>
                <h3 className="mb-2 text-lg font-semibold text-oma-cream">{t.technicalInfo}</h3>
                <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
                  <li>{t.technicalItem1}</li>
                  <li>{t.technicalItem2}</li>
                  <li>{t.technicalItem3}</li>
                </ul>
              </div>
            </div>
          </section>

          {/* How We Use Information */}
          <section>
            <div className="mb-4 flex items-center gap-3">
              <Lock className="h-6 w-6 shrink-0 text-oma-accent" />
              <h2 className="text-2xl font-semibold tracking-tight text-oma-cream">{t.useTitle}</h2>
            </div>
            <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
              <li>{t.useItem1}</li>
              <li>{t.useItem2}</li>
              <li>{t.useItem3}</li>
              <li>{t.useItem4}</li>
              <li>{t.useItem5}</li>
              <li>{t.useItem6}</li>
              <li>{t.useItem7}</li>
              <li>{t.useItem8}</li>
            </ul>
          </section>

          {/* Image Processing */}
          <section>
            <div className="rounded-2xl border border-oma-tech/35 bg-oma-tech/[0.08] p-6 shadow-inner">
              <h3 className="mb-3 text-lg font-semibold text-oma-cream">{t.imageTitle}</h3>
              <p className="mb-3 leading-relaxed text-oma-muted">{t.imageText}</p>
              <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
                <li>{t.imageItem1}</li>
                <li>{t.imageItem2}</li>
                <li>{t.imageItem3}</li>
                <li>{t.imageItem4}</li>
              </ul>
            </div>
          </section>

          {/* Data Sharing */}
          <section>
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.sharingTitle}</h2>
            <p className="mb-3 leading-relaxed text-oma-muted">{t.sharingText}</p>
            <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
              <li>
                <strong className="font-semibold text-oma-cream">{t.sharingItem1}</strong> {t.sharingItem1Desc}
              </li>
              <li>
                <strong className="font-semibold text-oma-cream">{t.sharingItem2}</strong> {t.sharingItem2Desc}
              </li>
              <li>
                <strong className="font-semibold text-oma-cream">{t.sharingItem3}</strong> {t.sharingItem3Desc}
              </li>
              <li>
                <strong className="font-semibold text-oma-cream">{t.sharingItem4}</strong> {t.sharingItem4Desc}
              </li>
            </ul>
          </section>

          {/* Data Security */}
          <section>
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.securityTitle}</h2>
            <p className="mb-3 leading-relaxed text-oma-muted">{t.securityText}</p>
            <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
              <li>{t.securityItem1}</li>
              <li>{t.securityItem2}</li>
              <li>{t.securityItem3}</li>
              <li>{t.securityItem4}</li>
              <li>{t.securityItem5}</li>
            </ul>
          </section>

          {/* Your Rights */}
          <section>
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.rightsTitle}</h2>
            <p className="mb-3 leading-relaxed text-oma-muted">{t.rightsText}</p>
            <ul className="ml-4 list-inside list-disc space-y-2 text-oma-muted">
              <li>{t.rightsItem1}</li>
              <li>{t.rightsItem2}</li>
              <li>{t.rightsItem3}</li>
              <li>{t.rightsItem4}</li>
              <li>{t.rightsItem5}</li>
              <li>{t.rightsItem6}</li>
              <li>{t.rightsItem7}</li>
            </ul>
            <p className="mt-4 leading-relaxed text-oma-muted">
              {t.rightsContact}{' '}
              <a href="mailto:contato@omafit.co" className="font-medium text-oma-accent hover:underline">
                contato@omafit.co
              </a>
            </p>
          </section>

          {/* Data Retention */}
          <section>
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.retentionTitle}</h2>
            <p className="leading-relaxed text-oma-muted">{t.retentionText}</p>
          </section>

          {/* Cookies */}
          <section>
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.cookiesTitle}</h2>
            <p className="leading-relaxed text-oma-muted">{t.cookiesText}</p>
          </section>

          {/* Children's Privacy */}
          <section>
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.minorsTitle}</h2>
            <p className="leading-relaxed text-oma-muted">{t.minorsText}</p>
          </section>

          {/* Changes to Policy */}
          <section>
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.changesTitle}</h2>
            <p className="leading-relaxed text-oma-muted">{t.changesText}</p>
          </section>

          {/* Contact */}
          <section className="rounded-2xl border border-oma-accent/25 bg-oma-canvas/50 p-6">
            <h2 className="mb-4 text-2xl font-semibold tracking-tight text-oma-cream">{t.contactTitle}</h2>
            <p className="mb-4 leading-relaxed text-oma-muted">{t.contactText}</p>
            <div className="space-y-2 text-oma-muted">
              <p>
                <strong className="font-semibold text-oma-cream">{t.emailLabel}</strong>{' '}
                <a href="mailto:contato@omafit.co" className="font-medium text-oma-accent hover:underline">
                  contato@omafit.co
                </a>
              </p>
            </div>
          </section>

        </div>
      </main>
    </div>
  );
}
