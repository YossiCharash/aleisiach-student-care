import { apiClient, buildPdfUrl } from "@/lib/api/client";
import type {
  AccessibleInstitutionsResponse,
  NetworkManagerResponse,
  WorkshopResponse,
  WorkshopUpsertRequest,
  DetailOptionField,
  DetailOptionResponse,
  DetailOptionUpdate,
  DiagnosisCatalogResponse,
  InstitutionCreateRequest,
  InstitutionResponse,
  InstitutionSummary,
  InstitutionUpdateRequest,
  DiagnosisCatalogUpdate,
  FunctionalReportCreateRequest,
  FunctionalReportEntryResponse,
  FunctionalReportHistoryResponse,
  FunctionalReportUpdateRequest,
  IncidentReportEntryResponse,
  IncidentReportFields,
  IncidentReportHistoryResponse,
  HealthDomainInfo,
  HealthRecordHistoryResponse,
  HealthRecordRequest,
  HealthRecordResponse,
  RiskAssessmentEntryResponse,
  RiskAssessmentHistoryResponse,
  RiskAssessmentRequest,
  RiskCategory,
  RiskDomainInfo,
  RiskDomainUpdate,
  StaffMember,
  ReceptionReportResponse,
  ReceptionReportUpsertRequest,
  MedicalSummaryCreateRequest,
  MedicalSummaryEntryResponse,
  MedicalSummaryFields,
  MedicalSummaryHistoryResponse,
  SupportedEmploymentResponse,
  SupportedEmploymentUpsertRequest,
  InvitationCommand,
  LabelResponse,
  LabelTreeNode,
  LoginRequest,
  LoginResponse,
  MeetingCreateRequest,
  MeetingRating,
  MeetingResponse,
  MeetingUpdateRequest,
  NamedTaxonomyUpdate,
  PasswordChangeRequest,
  PasswordChangeResponse,
  PlanCreateRequest,
  PlanResponse,
  ProgramResponse,
  ProgramUpsertRequest,
  SkillRatings,
  SkillResponse,
  SkillUpdate,
  SocialNoteCreateRequest,
  SocialNoteEntryResponse,
  SocialNoteReportResponse,
  SocialNoteUpdateRequest,
  SolutionResponse,
  SolutionUpdate,
  StudentCreateRequest,
  StudentDetailsResponse,
  StudentDetailsUpsertRequest,
  StudentResponse,
  StudentUpdateRequest,
  UserResponse,
  UserUpdateRequest,
} from "@/lib/api/types";

export const authApi = {
  login: (body: LoginRequest): Promise<LoginResponse> =>
    apiClient.postPublic<LoginResponse>("/auth/login", body),
  logout: (): Promise<void> => apiClient.post<void>("/auth/logout"),
  acceptInvitation: (body: {
    token: string;
    username: string;
    password: string;
  }): Promise<UserResponse> =>
    apiClient.postPublic<UserResponse>("/auth/invitations/accept", body),
  requestPasswordReset: (email: string): Promise<void> =>
    apiClient.postPublic<void>("/auth/password-reset/request", { email }),
  confirmPasswordReset: (token: string, newPassword: string): Promise<void> =>
    apiClient.postPublic<void>("/auth/password-reset/confirm", {
      token,
      new_password: newPassword,
    }),
  createInvitation: (body: InvitationCommand): Promise<UserResponse> =>
    apiClient.post<UserResponse>("/auth/invitations", body),
  changePassword: (body: PasswordChangeRequest): Promise<PasswordChangeResponse> =>
    apiClient.post<PasswordChangeResponse>("/auth/password/change", body),
  institutions: (): Promise<AccessibleInstitutionsResponse> =>
    apiClient.get<AccessibleInstitutionsResponse>("/auth/institutions"),
  switchInstitution: (institutionId: string): Promise<AccessibleInstitutionsResponse> =>
    apiClient.put<AccessibleInstitutionsResponse>("/auth/active-institution", {
      institution_id: institutionId,
    }),
};

export const institutionsApi = {
  list: (): Promise<InstitutionSummary[]> =>
    apiClient.get<InstitutionSummary[]>("/institutions"),
  create: (body: InstitutionCreateRequest): Promise<InstitutionResponse> =>
    apiClient.post<InstitutionResponse>("/institutions", body),
  update: (
    institutionId: string,
    body: InstitutionUpdateRequest
  ): Promise<InstitutionResponse> =>
    apiClient.patch<InstitutionResponse>(`/institutions/${institutionId}`, body),
  resendManagerInvitation: (institutionId: string): Promise<InstitutionResponse> =>
    apiClient.post<InstitutionResponse>(
      `/institutions/${institutionId}/manager-invitation`
    ),
  deactivate: (institutionId: string): Promise<InstitutionResponse> =>
    apiClient.post<InstitutionResponse>(`/institutions/${institutionId}/deactivate`),
  activate: (institutionId: string): Promise<InstitutionResponse> =>
    apiClient.post<InstitutionResponse>(`/institutions/${institutionId}/activate`),
  remove: (institutionId: string, password: string): Promise<void> =>
    apiClient.del<void>(`/institutions/${institutionId}`, { password }),
};

export const networkManagersApi = {
  list: (): Promise<NetworkManagerResponse[]> =>
    apiClient.get<NetworkManagerResponse[]>("/network-managers"),
  setInstitutions: (
    userId: string,
    institutionIds: string[]
  ): Promise<NetworkManagerResponse> =>
    apiClient.put<NetworkManagerResponse>(`/network-managers/${userId}`, {
      institution_ids: institutionIds,
    }),
};

export const usersApi = {
  list: (): Promise<UserResponse[]> => apiClient.get<UserResponse[]>("/users"),
  update: (userId: string, body: UserUpdateRequest): Promise<UserResponse> =>
    apiClient.patch<UserResponse>(`/users/${userId}`, body),
  resendInvitation: (userId: string): Promise<UserResponse> =>
    apiClient.post<UserResponse>(`/users/${userId}/resend-invitation`),
  disable: (userId: string): Promise<UserResponse> =>
    apiClient.post<UserResponse>(`/users/${userId}/disable`),
  enable: (userId: string): Promise<UserResponse> =>
    apiClient.post<UserResponse>(`/users/${userId}/enable`),
};

export const workshopsApi = {
  list: (): Promise<WorkshopResponse[]> =>
    apiClient.get<WorkshopResponse[]>("/workshops"),
  listArchived: (): Promise<WorkshopResponse[]> =>
    apiClient.get<WorkshopResponse[]>("/workshops/archived"),
  create: (body: WorkshopUpsertRequest): Promise<WorkshopResponse> =>
    apiClient.post<WorkshopResponse>("/workshops", body),
  update: (workshopId: string, body: WorkshopUpsertRequest): Promise<WorkshopResponse> =>
    apiClient.patch<WorkshopResponse>(`/workshops/${workshopId}`, body),
  archive: (workshopId: string): Promise<WorkshopResponse> =>
    apiClient.post<WorkshopResponse>(`/workshops/${workshopId}/archive`),
  restore: (workshopId: string): Promise<WorkshopResponse> =>
    apiClient.post<WorkshopResponse>(`/workshops/${workshopId}/restore`),
};

export const studentsApi = {
  list: (): Promise<StudentResponse[]> => apiClient.get<StudentResponse[]>("/students"),
  get: (studentId: string): Promise<StudentResponse> =>
    apiClient.get<StudentResponse>(`/students/${studentId}`),
  create: (body: StudentCreateRequest): Promise<StudentResponse> =>
    apiClient.post<StudentResponse>("/students", body),
  update: (studentId: string, body: StudentUpdateRequest): Promise<StudentResponse> =>
    apiClient.patch<StudentResponse>(`/students/${studentId}`, body),
  archive: (studentId: string): Promise<StudentResponse> =>
    apiClient.post<StudentResponse>(`/students/${studentId}/archive`),
  listArchived: (): Promise<StudentResponse[]> =>
    apiClient.get<StudentResponse[]>("/students/archived"),
  restore: (studentId: string): Promise<StudentResponse> =>
    apiClient.post<StudentResponse>(`/students/${studentId}/restore`),
  remove: (studentId: string, password: string): Promise<void> =>
    apiClient.del<void>(`/students/${studentId}`, { password }),
};

export const programApi = {
  get: (studentId: string): Promise<ProgramResponse> =>
    apiClient.get<ProgramResponse>(`/students/${studentId}/program`),
  upsert: (studentId: string, body: ProgramUpsertRequest): Promise<ProgramResponse> =>
    apiClient.put<ProgramResponse>(`/students/${studentId}/program`, body),
  pdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/program/pdf`),
};

export const programPlansApi = {
  list: (studentId: string): Promise<PlanResponse[]> =>
    apiClient.get<PlanResponse[]>(`/students/${studentId}/program/plans`),
  create: (studentId: string, body: PlanCreateRequest): Promise<PlanResponse> =>
    apiClient.post<PlanResponse>(`/students/${studentId}/program/plans`, body),
  pdfUrl: (studentId: string, planId: string): string =>
    buildPdfUrl(`/students/${studentId}/program/plans/${planId}/pdf`),
  combinedPdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/program/plans/pdf`),
};

export const meetingsApi = {
  list: (studentId: string): Promise<MeetingResponse[]> =>
    apiClient.get<MeetingResponse[]>(`/students/${studentId}/meetings`),
  get: (studentId: string, meetingId: string): Promise<MeetingResponse> =>
    apiClient.get<MeetingResponse>(`/students/${studentId}/meetings/${meetingId}`),
  create: (studentId: string, body: MeetingCreateRequest): Promise<MeetingResponse> =>
    apiClient.post<MeetingResponse>(`/students/${studentId}/meetings`, body),
  updateSummary: (
    studentId: string,
    meetingId: string,
    body: MeetingUpdateRequest
  ): Promise<MeetingResponse> =>
    apiClient.patch<MeetingResponse>(
      `/students/${studentId}/meetings/${meetingId}`,
      body
    ),
  pdfUrl: (studentId: string, meetingId: string): string =>
    buildPdfUrl(`/students/${studentId}/meetings/${meetingId}/pdf`),
};

export const detailsApi = {
  get: (studentId: string): Promise<StudentDetailsResponse> =>
    apiClient.get<StudentDetailsResponse>(`/students/${studentId}/details`),
  upsert: (
    studentId: string,
    body: StudentDetailsUpsertRequest
  ): Promise<StudentDetailsResponse> =>
    apiClient.put<StudentDetailsResponse>(`/students/${studentId}/details`, body),
  pdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/details/pdf`),
};

export const diagnosesApi = {
  list: (includeInactive = false): Promise<DiagnosisCatalogResponse[]> =>
    apiClient.get<DiagnosisCatalogResponse[]>(
      `/diagnoses?include_inactive=${includeInactive}`
    ),
  create: (name: string): Promise<DiagnosisCatalogResponse> =>
    apiClient.post<DiagnosisCatalogResponse>("/diagnoses", { name }),
  update: (
    diagnosisId: string,
    body: DiagnosisCatalogUpdate
  ): Promise<DiagnosisCatalogResponse> =>
    apiClient.patch<DiagnosisCatalogResponse>(`/diagnoses/${diagnosisId}`, body),
};

export const detailOptionsApi = {
  list: (includeInactive = false): Promise<DetailOptionResponse[]> =>
    apiClient.get<DetailOptionResponse[]>(
      `/detail-options?include_inactive=${includeInactive}`
    ),
  create: (field: DetailOptionField, name: string): Promise<DetailOptionResponse> =>
    apiClient.post<DetailOptionResponse>("/detail-options", { field, name }),
  update: (optionId: string, body: DetailOptionUpdate): Promise<DetailOptionResponse> =>
    apiClient.patch<DetailOptionResponse>(`/detail-options/${optionId}`, body),
};

export const socialNoteApi = {
  list: (studentId: string): Promise<SocialNoteReportResponse> =>
    apiClient.get<SocialNoteReportResponse>(`/students/${studentId}/social-note`),
  create: (
    studentId: string,
    body: SocialNoteCreateRequest
  ): Promise<SocialNoteEntryResponse> =>
    apiClient.post<SocialNoteEntryResponse>(`/students/${studentId}/social-note`, body),
  update: (
    studentId: string,
    entryId: string,
    body: SocialNoteUpdateRequest
  ): Promise<SocialNoteEntryResponse> =>
    apiClient.patch<SocialNoteEntryResponse>(
      `/students/${studentId}/social-note/${entryId}`,
      body
    ),
  archive: (studentId: string, entryId: string): Promise<SocialNoteEntryResponse> =>
    apiClient.post<SocialNoteEntryResponse>(
      `/students/${studentId}/social-note/${entryId}/archive`
    ),
  pdfUrl: (studentId: string, entryId: string): string =>
    buildPdfUrl(`/students/${studentId}/social-note/${entryId}/pdf`),
  combinedPdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/social-note/pdf`),
};

export const functionalReportApi = {
  list: (studentId: string): Promise<FunctionalReportHistoryResponse> =>
    apiClient.get<FunctionalReportHistoryResponse>(
      `/students/${studentId}/functional-report`
    ),
  signerCandidates: (studentId: string): Promise<StaffMember[]> =>
    apiClient.get<StaffMember[]>(
      `/students/${studentId}/functional-report/signer-candidates`
    ),
  create: (
    studentId: string,
    body: FunctionalReportCreateRequest
  ): Promise<FunctionalReportEntryResponse> =>
    apiClient.post<FunctionalReportEntryResponse>(
      `/students/${studentId}/functional-report`,
      body
    ),
  update: (
    studentId: string,
    entryId: string,
    body: FunctionalReportUpdateRequest
  ): Promise<FunctionalReportEntryResponse> =>
    apiClient.patch<FunctionalReportEntryResponse>(
      `/students/${studentId}/functional-report/${entryId}`,
      body
    ),
  archive: (studentId: string, entryId: string): Promise<FunctionalReportEntryResponse> =>
    apiClient.post<FunctionalReportEntryResponse>(
      `/students/${studentId}/functional-report/${entryId}/archive`
    ),
  pdfUrl: (studentId: string, entryId: string): string =>
    buildPdfUrl(`/students/${studentId}/functional-report/${entryId}/pdf`),
  combinedPdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/functional-report/pdf`),
};

export const incidentReportApi = {
  list: (studentId: string): Promise<IncidentReportHistoryResponse> =>
    apiClient.get<IncidentReportHistoryResponse>(
      `/students/${studentId}/incident-reports`
    ),
  signerCandidates: (studentId: string): Promise<StaffMember[]> =>
    apiClient.get<StaffMember[]>(
      `/students/${studentId}/incident-reports/signer-candidates`
    ),
  create: (
    studentId: string,
    body: IncidentReportFields
  ): Promise<IncidentReportEntryResponse> =>
    apiClient.post<IncidentReportEntryResponse>(
      `/students/${studentId}/incident-reports`,
      body
    ),
  update: (
    studentId: string,
    reportId: string,
    body: IncidentReportFields
  ): Promise<IncidentReportEntryResponse> =>
    apiClient.put<IncidentReportEntryResponse>(
      `/students/${studentId}/incident-reports/${reportId}`,
      body
    ),
  archive: (studentId: string, reportId: string): Promise<IncidentReportEntryResponse> =>
    apiClient.post<IncidentReportEntryResponse>(
      `/students/${studentId}/incident-reports/${reportId}/archive`
    ),
  pdfUrl: (studentId: string, reportId: string): string =>
    buildPdfUrl(`/students/${studentId}/incident-reports/${reportId}/pdf`),
  combinedPdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/incident-reports/pdf`),
};

export const riskDomainsApi = {
  list: (includeInactive = false): Promise<RiskDomainInfo[]> =>
    apiClient.get<RiskDomainInfo[]>(`/risk-domains?include_inactive=${includeInactive}`),
  create: (name: string, category: RiskCategory): Promise<RiskDomainInfo> =>
    apiClient.post<RiskDomainInfo>("/risk-domains", { name, category }),
  update: (domainId: string, body: RiskDomainUpdate): Promise<RiskDomainInfo> =>
    apiClient.patch<RiskDomainInfo>(`/risk-domains/${domainId}`, body),
};

export const riskAssessmentApi = {
  list: (studentId: string): Promise<RiskAssessmentHistoryResponse> =>
    apiClient.get<RiskAssessmentHistoryResponse>(
      `/students/${studentId}/risk-assessments`
    ),
  responsibleCandidates: (studentId: string): Promise<StaffMember[]> =>
    apiClient.get<StaffMember[]>(
      `/students/${studentId}/risk-assessments/responsible-candidates`
    ),
  create: (
    studentId: string,
    body: RiskAssessmentRequest
  ): Promise<RiskAssessmentEntryResponse> =>
    apiClient.post<RiskAssessmentEntryResponse>(
      `/students/${studentId}/risk-assessments`,
      body
    ),
  update: (
    studentId: string,
    assessmentId: string,
    body: RiskAssessmentRequest
  ): Promise<RiskAssessmentEntryResponse> =>
    apiClient.put<RiskAssessmentEntryResponse>(
      `/students/${studentId}/risk-assessments/${assessmentId}`,
      body
    ),
  archive: (
    studentId: string,
    assessmentId: string
  ): Promise<RiskAssessmentEntryResponse> =>
    apiClient.post<RiskAssessmentEntryResponse>(
      `/students/${studentId}/risk-assessments/${assessmentId}/archive`
    ),
  pdfUrl: (studentId: string, assessmentId: string): string =>
    buildPdfUrl(`/students/${studentId}/risk-assessments/${assessmentId}/pdf`),
  combinedPdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/risk-assessments/pdf`),
};

export const healthDomainsApi = {
  list: (includeInactive = false): Promise<HealthDomainInfo[]> =>
    apiClient.get<HealthDomainInfo[]>(
      `/health-domains?include_inactive=${includeInactive}`
    ),
  create: (name: string): Promise<HealthDomainInfo> =>
    apiClient.post<HealthDomainInfo>("/health-domains", { name }),
  update: (domainId: string, body: RiskDomainUpdate): Promise<HealthDomainInfo> =>
    apiClient.patch<HealthDomainInfo>(`/health-domains/${domainId}`, body),
};

export const healthRecordsApi = {
  list: (studentId: string): Promise<HealthRecordHistoryResponse> =>
    apiClient.get<HealthRecordHistoryResponse>(`/students/${studentId}/health-records`),
  responsibleCandidates: (studentId: string): Promise<StaffMember[]> =>
    apiClient.get<StaffMember[]>(
      `/students/${studentId}/health-records/responsible-candidates`
    ),
  create: (studentId: string, body: HealthRecordRequest): Promise<HealthRecordResponse> =>
    apiClient.post<HealthRecordResponse>(`/students/${studentId}/health-records`, body),
  update: (
    studentId: string,
    recordId: string,
    body: HealthRecordRequest
  ): Promise<HealthRecordResponse> =>
    apiClient.put<HealthRecordResponse>(
      `/students/${studentId}/health-records/${recordId}`,
      body
    ),
  archive: (studentId: string, recordId: string): Promise<HealthRecordResponse> =>
    apiClient.post<HealthRecordResponse>(
      `/students/${studentId}/health-records/${recordId}/archive`
    ),
  pdfUrl: (studentId: string, domainId?: string): string =>
    buildPdfUrl(
      `/students/${studentId}/health-records/pdf${domainId ? `?domain_id=${domainId}` : ""}`
    ),
};

export const receptionReportApi = {
  get: (studentId: string): Promise<ReceptionReportResponse> =>
    apiClient.get<ReceptionReportResponse>(`/students/${studentId}/reception-report`),
  upsert: (
    studentId: string,
    body: ReceptionReportUpsertRequest
  ): Promise<ReceptionReportResponse> =>
    apiClient.put<ReceptionReportResponse>(
      `/students/${studentId}/reception-report`,
      body
    ),
  pdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/reception-report/pdf`),
};

export const medicalSummaryApi = {
  list: (studentId: string): Promise<MedicalSummaryHistoryResponse> =>
    apiClient.get<MedicalSummaryHistoryResponse>(
      `/students/${studentId}/medical-summary`
    ),
  create: (
    studentId: string,
    body: MedicalSummaryCreateRequest
  ): Promise<MedicalSummaryEntryResponse> =>
    apiClient.post<MedicalSummaryEntryResponse>(
      `/students/${studentId}/medical-summary`,
      body
    ),
  update: (
    studentId: string,
    entryId: string,
    body: MedicalSummaryFields
  ): Promise<MedicalSummaryEntryResponse> =>
    apiClient.put<MedicalSummaryEntryResponse>(
      `/students/${studentId}/medical-summary/${entryId}`,
      body
    ),
  archive: (studentId: string, entryId: string): Promise<MedicalSummaryEntryResponse> =>
    apiClient.post<MedicalSummaryEntryResponse>(
      `/students/${studentId}/medical-summary/${entryId}/archive`
    ),
  pdfUrl: (studentId: string, entryId: string): string =>
    buildPdfUrl(`/students/${studentId}/medical-summary/${entryId}/pdf`),
  combinedPdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/medical-summary/pdf`),
};

export const supportedEmploymentApi = {
  get: (studentId: string): Promise<SupportedEmploymentResponse> =>
    apiClient.get<SupportedEmploymentResponse>(
      `/students/${studentId}/supported-employment`
    ),
  upsert: (
    studentId: string,
    body: SupportedEmploymentUpsertRequest
  ): Promise<SupportedEmploymentResponse> =>
    apiClient.put<SupportedEmploymentResponse>(
      `/students/${studentId}/supported-employment`,
      body
    ),
  pdfUrl: (studentId: string): string =>
    buildPdfUrl(`/students/${studentId}/supported-employment/pdf`),
};

export const taxonomyApi = {
  tree: (): Promise<LabelTreeNode[]> => apiClient.get<LabelTreeNode[]>("/taxonomy/tree"),
  listLabels: (includeInactive = false): Promise<LabelResponse[]> =>
    apiClient.get<LabelResponse[]>(
      `/taxonomy/labels?include_inactive=${includeInactive}`
    ),
  createLabel: (name: string): Promise<LabelResponse> =>
    apiClient.post<LabelResponse>("/taxonomy/labels", { name }),
  listSkills: (labelId: string, includeInactive = false): Promise<SkillResponse[]> =>
    apiClient.get<SkillResponse[]>(
      `/taxonomy/skills?label_id=${labelId}&include_inactive=${includeInactive}`
    ),
  listSolutions: (
    skillId: string,
    includeInactive = false
  ): Promise<SolutionResponse[]> =>
    apiClient.get<SolutionResponse[]>(
      `/taxonomy/solutions?skill_id=${skillId}&include_inactive=${includeInactive}`
    ),
  createSkill: (
    labelId: string,
    name: string,
    ratings: SkillRatings
  ): Promise<SkillResponse> =>
    apiClient.post<SkillResponse>("/taxonomy/skills", {
      label_id: labelId,
      name,
      ratings,
    }),
  createSolution: (
    skillId: string,
    text: string,
    rating: MeetingRating
  ): Promise<SolutionResponse> =>
    apiClient.post<SolutionResponse>("/taxonomy/solutions", {
      skill_id: skillId,
      text,
      rating,
    }),
  updateLabel: (labelId: string, body: NamedTaxonomyUpdate): Promise<LabelResponse> =>
    apiClient.patch<LabelResponse>(`/taxonomy/labels/${labelId}`, body),
  updateSkill: (skillId: string, body: SkillUpdate): Promise<SkillResponse> =>
    apiClient.patch<SkillResponse>(`/taxonomy/skills/${skillId}`, body),
  updateSolution: (solutionId: string, body: SolutionUpdate): Promise<SolutionResponse> =>
    apiClient.patch<SolutionResponse>(`/taxonomy/solutions/${solutionId}`, body),
};
