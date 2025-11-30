{{/*
Expand the name of the chart.
*/}}
{{- define "movie-ai.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
*/}}
{{- define "movie-ai.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "movie-ai.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "movie-ai.labels" -}}
helm.sh/chart: {{ include "movie-ai.chart" . }}
{{ include "movie-ai.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "movie-ai.selectorLabels" -}}
app.kubernetes.io/name: {{ include "movie-ai.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "movie-ai.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "movie-ai.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Redis full name
*/}}
{{- define "movie-ai.redis.fullname" -}}
{{- printf "%s-redis" (include "movie-ai.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
OpenSearch full name
*/}}
{{- define "movie-ai.opensearch.fullname" -}}
{{- printf "%s-opensearch" (include "movie-ai.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Fluent Bit full name
*/}}
{{- define "movie-ai.fluentbit.fullname" -}}
{{- printf "%s-fluent-bit" (include "movie-ai.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}
