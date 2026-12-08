import com.sun.source.tree.*;
import com.sun.source.util.JavacTask;
import com.sun.source.util.TreeScanner;
import com.sun.source.util.Trees;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import javax.lang.model.element.Modifier;
import javax.tools.ToolProvider;

/** Indexes source declarations without resolving Minecraft or other dependencies. */
class ApiIndex {
	public static void main(String[] args) throws Exception {
		var compiler = ToolProvider.getSystemJavaCompiler();
		var diagnostics = new javax.tools.DiagnosticCollector<javax.tools.JavaFileObject>();
		try (var files = compiler.getStandardFileManager(diagnostics, null, java.nio.charset.StandardCharsets.UTF_8);
			 var paths = Files.list(Path.of(args[0]))) {
			var task = (JavacTask) compiler.getTask(null, files, diagnostics, List.of("-proc:none"), null,
					files.getJavaFileObjectsFromPaths(paths.sorted().toList()));
			var positions = Trees.instance(task).getSourcePositions();
			for (var unit : task.parse()) {
				var blob = Path.of(unit.getSourceFile().toUri()).getFileName().toString().replace(".java", "");
				new TreeScanner<Void, String>() {
					void emit(Tree tree, String kind, String name) {
						var start = positions.getStartPosition(unit, tree);
						System.out.printf("%s\t%d\t%s\t%s%n", blob, unit.getLineMap().getLineNumber(start), kind, name);
					}

					@Override
					public Void visitClass(ClassTree type, String owner) {
						var flags = type.getModifiers().getFlags();
						if (flags.contains(Modifier.PRIVATE)) return null;
						var name = owner.isEmpty() ? type.getSimpleName().toString() : owner + "." + type.getSimpleName();
						emit(type, type.getKind().name(), name);
						for (var member : type.getMembers()) {
							if (member instanceof ClassTree nested) {
								scan(nested, name);
							} else if (member instanceof MethodTree method && visible(method.getModifiers())) {
								var parameters = method.getParameters().stream().map(p -> p.getType().toString()).toList();
								emit(method, "METHOD", name + "#" + method.getName() + "(" + String.join(", ", parameters) + ")");
							} else if (member instanceof VariableTree field && visible(field.getModifiers())) {
								emit(field, "FIELD", name + "#" + field.getName());
							}
						}
						return null;
					}

					boolean visible(ModifiersTree modifiers) {
						return !modifiers.getFlags().contains(Modifier.PRIVATE);
					}
				}.scan(unit, "");
			}
		}
		for (var diagnostic : diagnostics.getDiagnostics()) {
			System.err.println(diagnostic);
		}
		if (!diagnostics.getDiagnostics().isEmpty()) System.exit(1);
	}
}
