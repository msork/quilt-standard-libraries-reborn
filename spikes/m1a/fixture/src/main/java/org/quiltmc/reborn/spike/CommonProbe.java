/* SPDX-License-Identifier: Apache-2.0 */
package org.quiltmc.reborn.spike;

import org.quiltmc.loader.api.ModContainer;
import org.quiltmc.loader.api.QuiltLoader;
import org.quiltmc.loader.api.entrypoint.PreLaunchEntrypoint;

public final class CommonProbe implements PreLaunchEntrypoint {
	@Override
	public void onPreLaunch(ModContainer mod) {
		var loader = QuiltLoader.getModContainer("quilt_loader").orElseThrow();
		var resolver = QuiltLoader.getMappingResolver();
		var namespace = resolver.getCurrentRuntimeNamespace();
		if (!mod.metadata().id().equals("qsl_reborn_m1a")
				|| !loader.metadata().version().raw().equals("0.30.2")
				|| !namespace.equals("official") || resolver.getNamespaces().contains("intermediary")
				|| Runtime.version().feature() != 25) {
			throw new IllegalStateException("Unexpected M1A runtime: " + loader.metadata().version() + ", " + namespace);
		}
		System.out.println("M1A_COMMON_OK loader=0.30.2 namespace=" + namespace + " java=25");
	}
}
