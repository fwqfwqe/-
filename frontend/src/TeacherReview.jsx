import React, { useState } from 'react';
import './StudentPortal.css'; // Reusing styles for table and badges

function TeacherReview({ submissions, loading, onGrade }) {
    const [selectedSubmission, setSelectedSubmission] = useState(null);

    if (loading) return <div className="loading">加载中...</div>;

    return (
        <div className="submission-review">
            <div className="section-header">
                <h2>提交审阅</h2>
                <div className="refresh-btn-wrapper" style={{ float: 'right' }}>
                    {/* Optional: Add a refresh button here if needed */}
                </div>
            </div>

            <div className="experiments-table">
                <table>
                    <thead>
                        <tr>
                            <th>实验ID</th>
                            <th>学生ID</th>
                            <th>状态</th>
                            <th>提交时间</th>
                            <th>分数</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody>
                        {submissions.map(sub => (
                            <tr key={sub.id}>
                                <td>{sub.experiment_id}</td>
                                <td>{sub.student_id}</td>
                                <td>
                                    <span className={`status-badge ${sub.status === '已评分' ? 'success' : 'warning'}`}>
                                        {sub.status}
                                    </span>
                                </td>
                                <td>{sub.submit_time ? new Date(sub.submit_time).toLocaleString() : '-'}</td>
                                <td>{sub.score !== null ? sub.score : '-'}</td>
                                <td>
                                    {sub.status === '已提交' || sub.status === '已评分' ? (
                                        <button
                                            className="btn btn-small"
                                            onClick={() => setSelectedSubmission(sub)}
                                        >
                                            {sub.status === '已评分' ? '重新评分' : '评分'}
                                        </button>
                                    ) : '-'}
                                </td>
                            </tr>
                        ))}
                        {submissions.length === 0 && (
                            <tr>
                                <td colSpan="6" style={{ textAlign: 'center', padding: '2rem' }}>
                                    暂无提交记录
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>

            {selectedSubmission && (
                <GradingModal
                    submission={selectedSubmission}
                    onClose={() => setSelectedSubmission(null)}
                    onGrade={onGrade}
                />
            )}
        </div>
    );
}

function GradingModal({ submission, onClose, onGrade }) {
    const [score, setScore] = useState(submission.score || 80);
    const [comment, setComment] = useState(submission.teacher_comment || '');

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content" onClick={e => e.stopPropagation()} style={{ maxWidth: '500px' }}>
                <div className="modal-header">
                    <h2>作业评分</h2>
                    <button className="close-btn" onClick={onClose}>×</button>
                </div>

                <div className="modal-body">
                    <div style={{ marginBottom: '20px', padding: '15px', background: 'var(--bg-primary)', borderRadius: 'var(--radius-md)' }}>
                        <p><strong>实验ID:</strong> {submission.experiment_id}</p>
                        <p><strong>学生ID:</strong> {submission.student_id}</p>
                        <p><strong>提交内容:</strong></p>
                        <div className="notebook-viewer" style={{ maxHeight: '400px', overflow: 'auto', border: '1px solid #ddd', padding: '10px' }}>
                            <NotebookRenderer content={submission.notebook_content} />
                        </div>
                    </div>

                    <div className="form-group">
                        <label>分数 (0-100)</label>
                        <input
                            type="number"
                            min="0" max="100"
                            value={score}
                            onChange={e => setScore(Number(e.target.value))}
                        />
                    </div>

                    <div className="form-group">
                        <label>评语</label>
                        <textarea
                            value={comment}
                            onChange={e => setComment(e.target.value)}
                            placeholder="请输入评语..."
                            style={{
                                width: '100%',
                                padding: '10px',
                                background: 'var(--bg-primary)',
                                border: '1px solid var(--border-color)',
                                color: 'var(--text-primary)',
                                borderRadius: 'var(--radius-md)',
                                minHeight: '80px'
                            }}
                        />
                    </div>
                </div>

                <div className="modal-footer">
                    <button className="btn btn-secondary" onClick={onClose}>取消</button>
                    <button className="btn btn-primary" onClick={() => {
                        onGrade(submission.id, score, comment);
                        onClose();
                    }}>提交评分</button>
                </div>
            </div>
        </div>
    );
}

function NotebookRenderer({ content }) {
    if (!content) return <div className="text-gray-500">无内容</div>;

    let notebook;
    try {
        // If content is already an object, use it; otherwise parse string
        notebook = typeof content === 'string' ? JSON.parse(content) : content;
    } catch (e) {
        // Fallback for non-JSON content (e.g. error messages or plain text)
        return <pre className="whitespace-pre-wrap text-sm">{content}</pre>;
    }

    if (!notebook.cells || !Array.isArray(notebook.cells)) {
        return <pre className="whitespace-pre-wrap text-sm">{typeof content === 'string' ? content : JSON.stringify(content, null, 2)}</pre>;
    }

    return (
        <div className="notebook-cells">
            {notebook.cells.map((cell, index) => (
                <div key={index} className="cell mb-4" style={{ marginBottom: '16px' }}>
                    {/* Input/Source */}
                    <div className="cell-input" style={{ background: '#f5f5f5', padding: '8px', borderRadius: '4px', border: '1px solid #e0e0e0' }}>
                        <div style={{ fontSize: '0.75rem', color: '#666', marginBottom: '4px', fontFamily: 'monospace' }}>
                            [{cell.cell_type === 'code' ? (cell.execution_count || ' ') : ''}]:
                        </div>
                        {cell.cell_type === 'markdown' ? (
                            // Simple markdown rendering (just joining lines)
                            <div className="markdown-body" style={{ padding: '4px' }}>
                                {Array.isArray(cell.source) ? cell.source.join('').split('\n').map((line, i) => (
                                    <p key={i} style={{ margin: '4px 0' }}>{line}</p>
                                )) : cell.source}
                            </div>
                        ) : (
                            <pre style={{ margin: 0, fontFamily: 'Consolas, monospace', fontSize: '0.9rem', color: '#333' }}>
                                {Array.isArray(cell.source) ? cell.source.join('') : cell.source}
                            </pre>
                        )}
                    </div>

                    {/* Outputs for code cells */}
                    {cell.cell_type === 'code' && cell.outputs && cell.outputs.length > 0 && (
                        <div className="cell-output" style={{ marginTop: '4px', paddingLeft: '8px' }}>
                            {cell.outputs.map((output, outIndex) => (
                                <div key={outIndex}>
                                    {output.output_type === 'stream' && (
                                        <pre style={{ margin: 0, fontFamily: 'monospace', fontSize: '0.9rem', color: '#444' }}>
                                            {Array.isArray(output.text) ? output.text.join('') : output.text}
                                        </pre>
                                    )}
                                    {output.output_type === 'execute_result' && output.data && output.data['text/plain'] && (
                                        <pre style={{ margin: 0, fontFamily: 'monospace', fontSize: '0.9rem', color: '#444' }}>
                                            {Array.isArray(output.data['text/plain']) ? output.data['text/plain'].join('') : output.data['text/plain']}
                                        </pre>
                                    )}
                                    {/* Handle error tracebacks */}
                                    {output.output_type === 'error' && (
                                        <pre style={{ margin: 0, fontFamily: 'monospace', fontSize: '0.9rem', color: '#d32f2f', whiteSpace: 'pre-wrap' }}>
                                            {Array.isArray(output.traceback) ? output.traceback.join('\n') : output.traceback}
                                        </pre>
                                    )}
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            ))}
        </div>
    );
}

export default TeacherReview;
