import request from '@/utils/request'
import { createCrudApi } from './crud'

export const dbInstanceApi = {
  ...createCrudApi('/db/instances'),
  testConnection: (id) => request.post(`/db/instances/${id}/test-connection/`),
  status: (id) => request.get(`/db/instances/${id}/status/`),
  start: (id) => request.post(`/db/instances/${id}/start/`),
  stop: (id) => request.post(`/db/instances/${id}/stop/`),
  restart: (id) => request.post(`/db/instances/${id}/restart/`),
  databases: (id) => request.get(`/db/instances/${id}/databases/`),
  createDatabase: (id, data) => request.post(`/db/instances/${id}/create-database/`, data),
  dropDatabase: (id, data) => request.post(`/db/instances/${id}/drop-database/`, data),
  tables: (id, db) => request.get(`/db/instances/${id}/databases/${db}/tables/`),
  tableStructure: (id, db, table) => request.get(`/db/instances/${id}/databases/${db}/tables/${table}/structure/`),
  tableIndexes: (id, db, table) => request.get(`/db/instances/${id}/databases/${db}/tables/${table}/indexes/`),
  tableData: (id, db, table, params) => request.get(`/db/instances/${id}/databases/${db}/tables/${table}/data/`, { params }),
  createTable: (id, db, data) => request.post(`/db/instances/${id}/databases/${db}/create-table/`, data),
  dropTable: (id, db, table) => request.post(`/db/instances/${id}/databases/${db}/tables/${table}/drop/`),
  truncateTable: (id, db, table) => request.post(`/db/instances/${id}/databases/${db}/tables/${table}/truncate/`),
  executeSql: (id, db, data) => request.post(`/db/instances/${id}/databases/${db}/execute-sql/`, data),
  processlist: (id) => request.get(`/db/instances/${id}/processlist/`),
  variables: (id, params) => request.get(`/db/instances/${id}/variables/`, { params }),
  // Binlog
  binlogs: (id) => request.get(`/db/instances/${id}/binlogs/`),
  binlogStatus: (id) => request.get(`/db/instances/${id}/binlog-status/`),
  binlogEvents: (id, params) => request.get(`/db/instances/${id}/binlog-events/`, { params }),
  binlogConfig: (id) => request.get(`/db/instances/${id}/binlog-config/`),
  flushBinlogs: (id) => request.post(`/db/instances/${id}/flush-binlogs/`),
  purgeBinlogs: (id, data) => request.post(`/db/instances/${id}/purge-binlogs/`, data),
  // 慢查询
  slowQueryConfig: (id) => request.get(`/db/instances/${id}/slow-query-config/`),
  slowQueryToggle: (id, data) => request.post(`/db/instances/${id}/slow-query-toggle/`, data),
  slowQuerySetTime: (id, data) => request.post(`/db/instances/${id}/slow-query-set-time/`, data),
  slowQueries: (id, params) => request.get(`/db/instances/${id}/slow-queries/`, { params }),
  slowQueryLogFile: (id, params) => request.get(`/db/instances/${id}/slow-query-log-file/`, { params }),
}

export const sqlAuditApi = {
  ...createCrudApi('/db/sql-audit'),
  approve: (id, data) => request.post(`/db/sql-audit/${id}/approve/`, data),
  reject: (id, data) => request.post(`/db/sql-audit/${id}/reject/`, data),
  execute: (id) => request.post(`/db/sql-audit/${id}/execute/`),
}
