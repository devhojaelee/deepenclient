import { NextRequest, NextResponse } from 'next/server';
import { spawn } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import { getDatabase } from '@/lib/database';
import { validateUserAccess } from '@/lib/auth';

export async function POST(request: NextRequest) {
  try {
    const { companyName, customerId } = await request.json();

    if (!companyName) {
      return NextResponse.json({ error: 'Company name is required' }, { status: 400 });
    }

    // Validate user authentication
    const authResult = await validateUserAccess(request);
    if (!authResult.success) {
      return NextResponse.json({ error: authResult.error }, { status: 401 });
    }

    const userId = authResult.userId!;

    // Path to the Python script and virtual environment
    const pythonCwd = path.join(process.cwd(), '..');
    const mainScriptPath = path.join(pythonCwd, 'api_main.py');
    const venvPython = path.join(pythonCwd, 'venv', 'bin', 'python');
    
    // Check if files exist before proceeding
    if (!fs.existsSync(pythonCwd)) {
      console.error(`Python working directory does not exist: ${pythonCwd}`);
      return NextResponse.json({ error: 'Python environment not found' }, { status: 500 });
    }
    
    if (!fs.existsSync(mainScriptPath)) {
      console.error(`Python script not found: ${mainScriptPath}`);
      return NextResponse.json({ error: 'Python script not found' }, { status: 500 });
    }
    
    // Check if venv python exists, fallback to system python
    const pythonCmd = fs.existsSync(venvPython) ? venvPython : 'python3';
    
    console.log(`Using Python: ${pythonCmd}`);
    console.log(`Script path: ${mainScriptPath}`);
    console.log(`Working dir: ${pythonCwd}`);

    return new Promise((resolve) => {
      // Run the Python script with proper environment
      const pythonProcess = spawn(pythonCmd, [mainScriptPath, companyName, userId.toString()], {
        cwd: pythonCwd,
        stdio: ['pipe', 'pipe', 'pipe'],
        env: { 
          ...process.env, 
          PYTHONPATH: pythonCwd,
          PATH: `${path.join(pythonCwd, 'venv', 'bin')}:${process.env.PATH}`
        }
      });

      // Company name is already passed as argument, no need for stdin

      let stdout = '';
      let stderr = '';

      pythonProcess.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      pythonProcess.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      // Set timeout for long-running process
      const timeout = setTimeout(() => {
        pythonProcess.kill('SIGTERM');
        resolve(NextResponse.json({ 
          error: 'Python script timeout', 
          details: 'Process took too long to complete'
        }, { status: 500 }));
      }, 300000); // 5 minutes timeout

      pythonProcess.on('error', (error) => {
        clearTimeout(timeout);
        console.error('Failed to start Python process:', error);
        resolve(NextResponse.json({ 
          error: 'Failed to start Python process', 
          details: error.message 
        }, { status: 500 }));
      });

      pythonProcess.on('close', (code) => {
        clearTimeout(timeout);
        console.log(`Python process exited with code: ${code}`);
        console.log(`STDOUT: ${stdout}`);
        console.log(`STDERR: ${stderr}`);
        
        if (code !== 0) {
          resolve(NextResponse.json({ 
            error: 'Python script execution failed', 
            details: stderr,
            stdout: stdout,
            exitCode: code
          }, { status: 500 }));
          return;
        }

        // Parse the output to extract different sections
        const output = stdout;
        
        // Extract sales strategy report
        const salesReportMatch = output.match(/📋 SALES STRATEGY REPORT \(Quick Briefing\)\n={60}\n([\s\S]*?)(?=\n={60}|$)/);
        const salesReport = salesReportMatch ? salesReportMatch[1].trim() : '';

        // Extract comprehensive narrative report
        const narrativeReportMatch = output.match(/📚 COMPREHENSIVE NARRATIVE REPORT \(Deep Dive\)\n={60}\n([\s\S]*?)(?=\n={60}|$)/);
        const narrativeReport = narrativeReportMatch ? narrativeReportMatch[1].trim() : '';

        // Extract intermediate steps
        const intermediateStepsMatch = output.match(/--- 각 전문가의 중간 분석 과정 ---\n([\s\S]*?)\n-{32}/);
        const intermediateSteps = intermediateStepsMatch ? 
          intermediateStepsMatch[1].trim().split('\n').map(step => step.replace(/^✔️\s*/, '')) : [];

        // Extract JSON result from STDERR output
        let companyId = null;
        let pythonResult = null;
        try {
          const jsonMatch = stderr.match(/__JSON_RESULT__(.+?)__JSON_RESULT__/);
          if (jsonMatch) {
            pythonResult = JSON.parse(jsonMatch[1]);
            companyId = pythonResult.company_id;
            console.log('Extracted Python result:', pythonResult);
          }
        } catch (e) {
          console.log('Could not extract JSON from Python output:', e);
        }

        // Store research result in SQLite database
        const db = getDatabase();
        
        if (!companyId) {
          // Create new company analysis in database
          companyId = db.createCompany(userId, {
            company_name: companyName,
            industry: '기타',
            industry_summary: narrativeReport.substring(0, 500) || salesReport.substring(0, 500) || '분석 완료',
            financial_summary: '분석 완료',
            sales_insight: salesReport,
            narrative_report: narrativeReport
          });
        }

        // Store research result
        const researchResult = {
          companyId,
          companyName,
          salesReport,
          narrativeReport,
          intermediateSteps,
          rawOutput: output
        };

        if (customerId) {
          // Store research result with customer association
          try {
            import('../shared-data').then(({ addResearch }) => {
              addResearch(customerId, {
                company_name: companyName,
                industry: "Technology", // Extract from research
                keywords: [], // Extract from research
                industry_summary: salesReport || narrativeReport,
                sales_insight: salesReport,
                narrative_report: narrativeReport
              });
            }).catch(err => {
              console.error('Failed to store research result:', err);
            });
          } catch (err) {
            console.error('Failed to import shared-data:', err);
          }
        }

        resolve(NextResponse.json({
          success: true,
          ...researchResult
        }));
      });
    });

  } catch (error) {
    console.error('API Error:', error);
    return NextResponse.json({ 
      error: 'Internal server error', 
      details: error instanceof Error ? error.message : 'Unknown error' 
    }, { status: 500 });
  }
}