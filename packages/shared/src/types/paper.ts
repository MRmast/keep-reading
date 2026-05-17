export type PaperSource = 'arxiv' | 'pubmed' | 'rss';

export interface Paper {
  id: string;
  title: string;
  authors: string[];
  abstract: string;
  publishedAt: string;
  source: PaperSource;
  sourceId: string;
  sourceUrl: string;
  pdfUrl: string;
  categories: string[];
  tags: string[];
  localPdfPath?: string;
  status: PaperStatus;
  analysis?: PaperAnalysis;
  createdAt: string;
  updatedAt: string;
}

export type PaperStatus = 'pending' | 'analyzing' | 'completed' | 'error';

export interface PaperAnalysis {
  summary: string;
  keyPoints: string[];
  methodology: string;
  conclusion: string;
  relatedWorks: string[];
  qualityScore?: number;
  modelUsed: string;
}

export interface PaperTranslation {
  paperId: string;
  sections: TranslationSection[];
  modelUsed: string;
}

export interface TranslationSection {
  id: string;
  section: string;
  originalText: string;
  translatedText: string;
}

export interface Collection {
  id: string;
  name: string;
  description?: string;
  color?: string;
  paperCount?: number;
  createdAt: string;
}

export interface PaperCollection {
  paperId: string;
  collectionId: string;
  notes?: string;
}